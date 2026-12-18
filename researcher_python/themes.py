"""Theme × source synthesis matrix (the method's critical-synthesis table).

The research-methods reference's Synthesis Matrix puts **themes** down the
side, individual **sources** across the top, brief notes/quotes in the cells
(empty cells are fine), and a final **synthesis** column for the author's
critical voice (§2.2, §7.2).  The cross-tab in :mod:`researcher_python.matrix`
answers a different question (dimension × triage count); this module renders
the themed matrix itself.

Matching is deliberately lexical and deterministic — strings in title,
abstract, keywords and notes — so the output is a note-taking scaffold, not an
automated literature review.  Themes can be supplied explicitly
(``"Name=term1,term2"``) or derived from the included papers' ``keywords``.
"""

from __future__ import annotations

import csv
import io
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ConfigurationError
from .format import bibtex_pairs
from .models import TRIAGE_LABELS, Paper
from .sources.base import squash_text

__all__ = [
    "DEFAULT_DERIVED_THEMES",
    "DEFAULT_MIN_THEME_PAPERS",
    "Theme",
    "ThemedSynthesis",
    "derive_themes",
    "load_themes_file",
    "match_theme",
    "parse_theme_flag",
    "render_themed_csv",
    "render_themed_markdown",
    "themed_synthesis",
]

DEFAULT_DERIVED_THEMES = 12
DEFAULT_MIN_THEME_PAPERS = 2
_SNIPPET_WIDTH = 160


def _fold(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "").lower()).strip()


@dataclass(frozen=True, slots=True)
class Theme:
    name: str
    terms: tuple[str, ...]

    def __post_init__(self) -> None:
        name = " ".join(str(self.name or "").split())
        if not name:
            raise ConfigurationError("a theme needs a name")
        cleaned: list[str] = []
        seen: set[str] = set()
        for term in self.terms:
            text = " ".join(str(term or "").split())
            if not text:
                continue
            key = text.casefold()
            if key in seen:
                continue
            seen.add(key)
            cleaned.append(text)
        if not cleaned:
            raise ConfigurationError(f"theme {name!r} needs at least one term")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "terms", tuple(cleaned))

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "terms": list(self.terms)}


def parse_theme_flag(value: str) -> Theme:
    """Parse ``"Theme name=term1,term2"`` from a CLI flag."""
    if not isinstance(value, str) or "=" not in value:
        raise ConfigurationError(
            f"theme must look like 'Name=term1,term2', got {value!r}"
        )
    name, raw_terms = value.split("=", 1)
    terms = tuple(part.strip() for part in raw_terms.split(",") if part.strip())
    return Theme(name=name, terms=terms)


def load_themes_file(path: str | Path) -> tuple[Theme, ...]:
    target = Path(path)
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigurationError(f"cannot read themes file {target}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigurationError(
            f"themes file {target} is not valid JSON: {exc}"
        ) from exc
    if isinstance(payload, Mapping):
        raw = payload.get("themes", payload)
        if isinstance(raw, Mapping):
            mapped: list[Theme] = []
            for name, terms in raw.items():
                if isinstance(terms, str):
                    terms = (terms,)
                if not isinstance(terms, (list, tuple)):
                    raise ConfigurationError(
                        f"theme {name!r} needs a 'terms' list"
                    )
                mapped.append(
                    Theme(name=str(name), terms=tuple(str(t) for t in terms))
                )
            return tuple(mapped)
        payload = raw
    if not isinstance(payload, list):
        raise ConfigurationError(
            "themes file must be a list of {name, terms} objects or a mapping"
        )
    themes: list[Theme] = []
    for item in payload:
        if not isinstance(item, Mapping):
            raise ConfigurationError(
                "each theme entry must be an object with name and terms"
            )
        terms = item.get("terms")
        if isinstance(terms, str):
            terms = [terms]
        if not isinstance(terms, (list, tuple)):
            raise ConfigurationError(
                f"theme {item.get('name')!r} needs a 'terms' list"
            )
        themes.append(
            Theme(name=str(item.get("name") or ""), terms=tuple(str(t) for t in terms))
        )
    return tuple(themes)


def derive_themes(
    papers: Iterable[Paper],
    *,
    top: int = DEFAULT_DERIVED_THEMES,
    min_papers: int = DEFAULT_MIN_THEME_PAPERS,
) -> tuple[Theme, ...]:
    """Derive themes from keywords shared by at least ``min_papers`` papers."""
    if top < 1 or min_papers < 1:
        raise ConfigurationError("top and min_papers must be positive integers")
    counts: dict[str, int] = defaultdict(int)
    display: dict[str, str] = {}
    ordered = sorted(
        papers,
        key=lambda p: (p.primary_id() or "", p.title.casefold(), p.year or 0),
    )
    for paper in ordered:
        seen_here: set[str] = set()
        for keyword in paper.keywords:
            term = squash_text(keyword)
            if not term:
                continue
            key = term.casefold()
            if key in seen_here:
                continue
            seen_here.add(key)
            counts[key] += 1
            display.setdefault(key, term)
    ranked = [
        (count, display[key], key)
        for key, count in counts.items()
        if count >= min_papers
    ]
    ranked.sort(key=lambda item: (-item[0], item[1].casefold(), item[2]))
    return tuple(Theme(name=label, terms=(label,)) for _, label, _ in ranked[:top])


def _field_pairs(paper: Paper) -> tuple[tuple[str, str], ...]:
    return (
        ("notes", paper.notes or ""),
        ("keywords", "; ".join(paper.keywords)),
        ("title", paper.title or ""),
        ("abstract", paper.abstract or ""),
    )


def match_theme(
    paper: Paper, theme: Theme, *, width: int = _SNIPPET_WIDTH
) -> str:
    """A short snippet where ``theme`` matches ``paper``, or ``""``.

    Field order prefers the reader's own notes, then keywords, title and
    abstract.  The first theme term found in the first matching field wins so
    the result is deterministic; whitespace is collapsed and long snippets are
    truncated to ``width`` characters.
    """
    for _field, raw in _field_pairs(paper):
        text = squash_text(raw)
        if not text:
            continue
        lowered = _fold(text)
        for term in theme.terms:
            needle = _fold(term)
            if not needle:
                continue
            position = lowered.find(needle)
            if position == -1:
                continue
            if len(text) <= width:
                snippet = text
            else:
                start = max(0, position - width // 3)
                snippet = text[start : start + width].strip()
                if start > 0:
                    snippet = "…" + snippet
                if start + width < len(text):
                    snippet = snippet + "…"
            return snippet
    return ""


@dataclass(frozen=True, slots=True)
class ThemedSynthesis:
    themes: tuple[Theme, ...]
    columns: tuple[dict[str, str], ...]
    rows: tuple[dict[str, str], ...]
    labels: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "themes": [t.to_dict() for t in self.themes],
            "columns": [dict(c) for c in self.columns],
            "rows": [dict(r) for r in self.rows],
            "labels": list(self.labels),
            "warnings": list(self.warnings),
        }


def _label_tuple(labels: Sequence[str] | None) -> tuple[str, ...]:
    if labels is None:
        return ("core", "general")
    chosen = tuple(str(label) for label in labels)
    unknown = [label for label in chosen if label not in TRIAGE_LABELS]
    if unknown:
        raise ConfigurationError(
            f"unknown label(s) {', '.join(unknown)}; expected one of "
            f"{', '.join(TRIAGE_LABELS)}"
        )
    return chosen


def themed_synthesis(
    papers: Iterable[Paper],
    themes: Sequence[Theme] | None = None,
    *,
    cite_keys: Mapping[str, str] | None = None,
    labels: Sequence[str] | None = None,
    min_theme_papers: int = DEFAULT_MIN_THEME_PAPERS,
    top_themes: int = DEFAULT_DERIVED_THEMES,
    require_screening: bool = False,
) -> ThemedSynthesis:
    """Build the theme × source matrix for the included (default core+general) set."""
    all_papers = list(papers)
    from . import matrix as matrix_mod

    matrix_mod._gate(all_papers, require_screening)
    chosen_labels = _label_tuple(labels)
    included = [
        paper for paper in all_papers if paper.triage_label() in chosen_labels
    ]
    if not included:
        raise ConfigurationError(
            f"no records labelled {', '.join(chosen_labels)}; screen the set first"
        )
    pairs = bibtex_pairs(included)
    mapping = dict(cite_keys or {})
    entries: list[tuple[Paper, str]] = []
    for paper, generated, _entry in pairs:
        identifier = paper.primary_id() or paper.title_key()
        key = mapping.get(identifier, generated) if cite_keys else generated
        entries.append((paper, key))
    entries.sort(key=lambda item: (item[1].casefold(), item[1]))
    warnings: list[str] = []
    if themes is None:
        theme_tuple = derive_themes(
            included, top=top_themes, min_papers=min_theme_papers
        )
        if not theme_tuple:
            warnings.append(
                "no shared keywords found; supply themes explicitly "
                "(--theme Name=term1,term2 or --themes-file)"
            )
    else:
        theme_tuple = tuple(themes)
        if not theme_tuple:
            warnings.append("no themes supplied")

    columns = tuple(
        {
            "cite_key": key,
            "key": paper.primary_id() or paper.title_key() or "",
            "title": squash_text(paper.title),
            "year": "" if paper.year is None else str(paper.year),
        }
        for paper, key in entries
    )
    rows: list[dict[str, str]] = []
    for theme in theme_tuple:
        row: dict[str, str] = {"theme": theme.name}
        for paper, key in entries:
            row[key] = match_theme(paper, theme)
        row["synthesis"] = ""
        rows.append(row)
    return ThemedSynthesis(
        themes=theme_tuple,
        columns=columns,
        rows=tuple(rows),
        labels=chosen_labels,
        warnings=tuple(warnings),
    )


def _fieldnames(result: ThemedSynthesis) -> list[str]:
    return ["theme", *[c["cite_key"] for c in result.columns], "synthesis"]


def render_themed_csv(result: ThemedSynthesis) -> str:
    names = _fieldnames(result)
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer, fieldnames=names, lineterminator="\n", quoting=csv.QUOTE_MINIMAL
    )
    writer.writeheader()
    for row in result.rows:
        writer.writerow({name: row.get(name, "") for name in names})
    return buffer.getvalue()


def _md_cell(value: str) -> str:
    text = squash_text(value)
    return text.replace("\\", "\\\\").replace("|", "\\|") if text else ""


def render_themed_markdown(result: ThemedSynthesis) -> str:
    names = _fieldnames(result)
    lines = [
        "| " + " | ".join(_md_cell(name) for name in names) + " |",
        "| " + " | ".join("---" for _ in names) + " |",
    ]
    for row in result.rows:
        lines.append(
            "| " + " | ".join(_md_cell(row.get(name, "")) for name in names) + " |"
        )
    return "\n".join(lines) + "\n"
