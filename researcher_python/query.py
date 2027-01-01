"""Declarative concept-group queries (the method's ``OR``/``AND`` search).

A free-text query is one string.  The research-methods reference asks for a
topic to be expressed as **concepts**, each with alternative terms (synonyms,
spellings, jargon), joined with ``OR`` inside a concept and ``AND`` across
concepts::

    ("agentic AI" OR "autonomous agents") AND ("security" OR "data poisoning")

:class:`QueryPlan` is the JSON-able description of that structure.  It is
compiled two ways because sources differ: a boolean string is pushed to
adapters that declare ``Capabilities.boolean_query``, and plain sources are
queried once per variant and union-merged by the pipeline.  The plan itself is
recorded in the workspace log, so the strategy is auditable and replayable.
"""

from __future__ import annotations

import itertools
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from ._io import read_text
from .errors import ConfigurationError
from .relevance import query_terms

__all__ = [
    "DEFAULT_MAX_VARIANTS",
    "Concept",
    "QueryPlan",
    "boolean_query",
    "flatten_terms",
    "load_query_plan",
    "parse_concept_flag",
    "query_variants",
]

#: Cap on the cartesian product of concept terms.  A plan with many concepts
#: and many alternatives is a combinatorial explosion; refuse it explicitly
#: rather than issuing hundreds of network calls or silently dropping terms.
DEFAULT_MAX_VARIANTS = 64


@dataclass(frozen=True, slots=True)
class Concept:
    """One concept and its alternative terms (``OR`` semantics within)."""

    texts: tuple[str, ...]

    def __post_init__(self) -> None:
        raw = self.texts
        if isinstance(raw, str):
            raw = (raw,)
        cleaned: list[str] = []
        seen: set[str] = set()
        for value in raw:
            if not isinstance(value, str):
                raise ConfigurationError(
                    f"concept terms must be strings, got {type(value).__name__}"
                )
            term = " ".join(value.split())
            if not term:
                continue
            folded = term.lower()
            if folded in seen:
                continue
            seen.add(folded)
            cleaned.append(term)
        if not cleaned:
            raise ConfigurationError("a concept needs at least one non-empty term")
        object.__setattr__(self, "texts", tuple(cleaned))

    def to_dict(self) -> list[str]:
        return list(self.texts)

    @classmethod
    def from_value(cls, value: Any) -> "Concept":
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            return cls((value,))
        if isinstance(value, Mapping):
            value = value.get("terms", value.get("texts", ()))
        if isinstance(value, (list, tuple)):
            return cls(tuple(str(x) for x in value))
        raise ConfigurationError(
            f"a concept must be a list of terms or a string, got {type(value).__name__}"
        )


@dataclass(frozen=True, slots=True)
class QueryPlan:
    """A topic expressed as ordered concepts (``AND`` semantics across)."""

    concepts: tuple[Concept, ...]
    label: str = ""

    def __post_init__(self) -> None:
        concepts = tuple(
            c if isinstance(c, Concept) else Concept.from_value(c)
            for c in self.concepts
        )
        if not concepts:
            raise ConfigurationError("a query plan needs at least one concept")
        object.__setattr__(self, "concepts", concepts)
        object.__setattr__(self, "label", " ".join(str(self.label or "").split()))

    @property
    def query(self) -> str:
        """A single-string label for logs/summaries (label, else boolean form)."""
        return self.label or boolean_query(self)

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "concepts": [c.to_dict() for c in self.concepts],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "QueryPlan":
        if not isinstance(data, Mapping):
            raise ConfigurationError(
                f"a query plan must be a JSON object, got {type(data).__name__}"
            )
        raw = data.get("concepts")
        if not isinstance(raw, (list, tuple)) or not raw:
            raise ConfigurationError("a query plan needs a non-empty 'concepts' list")
        return cls(
            concepts=tuple(Concept.from_value(item) for item in raw),
            label=str(data.get("label") or ""),
        )

    @classmethod
    def from_concepts(
        cls, concepts: Sequence[Any], *, label: str = ""
    ) -> "QueryPlan":
        return cls(
            concepts=tuple(Concept.from_value(item) for item in concepts),
            label=label,
        )


def _quote(term: str) -> str:
    escaped = term.replace('"', '\\"')
    return f'"{escaped}"'


def boolean_query(plan: QueryPlan) -> str:
    """Render the plan as a boolean query string.

    ``("a" OR "b") AND ("c")`` — deterministic, with every term quoted so
    multi-word phrases stay one unit.  Wildcards inside a term (e.g.
    ``vulnerab*``) are preserved as written.
    """
    groups = [
        "(" + " OR ".join(_quote(term) for term in concept.texts) + ")"
        for concept in plan.concepts
    ]
    return " AND ".join(groups)


def query_variants(
    plan: QueryPlan, *, max_variants: int = DEFAULT_MAX_VARIANTS
) -> list[tuple[str, ...]]:
    """Deterministic cartesian product: one term from each concept per variant.

    Order follows concept order and term order in the plan, so the same plan
    always produces the same variants.  Raises :class:`ConfigurationError` when
    the product exceeds ``max_variants`` rather than silently truncating it.
    """
    if max_variants < 1:
        raise ConfigurationError(
            f"max_variants must be positive, got {max_variants!r}"
        )
    size = 1
    for concept in plan.concepts:
        size *= len(concept.texts)
    if size > max_variants:
        raise ConfigurationError(
            f"query plan expands to {size} variants, over the cap of "
            f"{max_variants}; narrow the concept terms or raise max_variants"
        )
    return [tuple(combo) for combo in itertools.product(*(c.texts for c in plan.concepts))]


def flatten_terms(plan: QueryPlan) -> list[str]:
    """Unique query terms across every concept, in order, for relevance scoring.

    Each alternative is tokenised through :func:`relevance.query_terms` (so
    stopwords and the literal ``OR`` never become scored terms), then
    de-duplicated.  A record matching any alternative of a concept gets
    coverage credit for that term.
    """
    terms: list[str] = []
    seen: set[str] = set()
    for concept in plan.concepts:
        for text in concept.texts:
            for term in query_terms(text):
                if term not in seen:
                    seen.add(term)
                    terms.append(term)
    return terms


def parse_concept_flag(value: str) -> Concept:
    """Parse a CLI ``--concept`` value: ``"term one | term two | term three"``."""
    if not isinstance(value, str):
        raise ConfigurationError(f"concept must be a string, got {type(value).__name__}")
    parts = [p.strip() for p in value.split("|")]
    if any(not p for p in parts):
        raise ConfigurationError(
            f"empty term in concept {value!r}; use 'term1|term2' with no blank terms"
        )
    return Concept(tuple(parts))


def load_query_plan(path: str | Path) -> QueryPlan:
    """Load a :class:`QueryPlan` from a JSON file."""
    target = Path(path)
    try:
        text = read_text(target)
    except OSError as exc:
        raise ConfigurationError(f"cannot read query plan {target}: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigurationError(
            f"query plan {target} is not valid JSON: {exc}"
        ) from exc
    return QueryPlan.from_dict(data)
