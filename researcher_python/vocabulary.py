"""Mine next-round keywords from the papers already read.

The research-methods loop says a round's value is as much in the **refined
keywords mined from reading** as in the hits it returns, and that the titles of
what a field cites are the field's own vocabulary (``docs/research-methods.md``
§2, §10 round 2).

This module is pure and deterministic: it reads titles and abstracts of the
records supplied and ranks candidate 1–2 word terms by a simple, explainable
score.  Terms already present in the query are flagged ``in_query`` so the
novel vocabulary is visible at a glance.  Fetching a core set's references is
the caller's job (CLI/library wrapper); no network happens here.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from ._markdown import md_cell
from .errors import ConfigurationError
from .models import Paper
from .relevance import STOPWORDS, query_terms

__all__ = [
    "DEFAULT_TOP_TERMS",
    "VocabularyReport",
    "VocabularyTerm",
    "mine_vocabulary",
]

DEFAULT_TOP_TERMS = 30

#: Q&A openers and generic words that add noise to a vocabulary list.
_EXTRA_STOPWORDS: frozenset[str] = frozenset(
    """
    how why what when where which who whom whose can could should would will
    may might must using based towards toward into from with without within
    among between during over under more most less least other others
    """.split()
)

_STOP = STOPWORDS | _EXTRA_STOPWORDS
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def _words(text: object) -> list[str]:
    return [
        word
        for word in _TOKEN_RE.findall(str(text or "").casefold())
        if len(word) >= 2
    ]


def _content_tokens(text: object) -> list[str]:
    return [word for word in _words(text) if word not in _STOP]


@dataclass(frozen=True, slots=True)
class VocabularyTerm:
    """One candidate keyword with its evidence."""

    term: str
    count: int
    papers: int
    title_count: int
    score: float
    in_query: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "term": self.term,
            "count": self.count,
            "papers": self.papers,
            "title_count": self.title_count,
            "score": self.score,
            "in_query": self.in_query,
        }


@dataclass(frozen=True, slots=True)
class VocabularyReport:
    """Ranked vocabulary candidates for one corpus."""

    terms: tuple[VocabularyTerm, ...]
    query: str = ""
    papers: int = 0
    reference_papers: int = 0

    @property
    def novel(self) -> tuple[VocabularyTerm, ...]:
        return tuple(t for t in self.terms if not t.in_query)

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "papers": self.papers,
            "reference_papers": self.reference_papers,
            "terms": [t.to_dict() for t in self.terms],
            "novel": [t.term for t in self.novel],
        }

    def to_markdown(self) -> str:
        lines = [
            "| term | count | papers | title_count | score | in_query |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for term in self.terms:
            lines.append(
                "| "
                + " | ".join(
                    [
                        md_cell(term.term),
                        str(term.count),
                        str(term.papers),
                        str(term.title_count),
                        f"{term.score:.4f}",
                        "yes" if term.in_query else "no",
                    ]
                )
                + " |"
            )
        return "\n".join(lines) + "\n"


def _is_in_query(term: str, query_set: set[str]) -> bool:
    words = term.split()
    return bool(words) and all(word in query_set for word in words)


def mine_vocabulary(
    papers: Iterable[Paper],
    query: str = "",
    *,
    references: Iterable[Paper] = (),
    top: int = DEFAULT_TOP_TERMS,
    max_ngram: int = 2,
) -> VocabularyReport:
    """Rank candidate terms from ``papers`` and optional ``references``.

    Deterministic: input records are sorted by identifier/title before
    counting, terms rank by ``(-score, -count, term)``, and a term is marked
    ``in_query`` when every token of it appears in the query's scoring terms.
    Titles weigh roughly twice abstracts in the score; no stemming or synonym
    expansion is attempted (the caller reads the list and decides).
    """
    if isinstance(top, bool) or not isinstance(top, int) or top < 1:
        raise ConfigurationError(f"top must be a positive integer, got {top!r}")
    if isinstance(max_ngram, bool) or not isinstance(max_ngram, int) or max_ngram < 1:
        raise ConfigurationError(
            f"max_ngram must be a positive integer, got {max_ngram!r}"
        )

    core_papers = sorted(
        list(papers),
        key=lambda p: (p.primary_id() or "", p.title.casefold(), p.year or 0),
    )
    ref_papers = sorted(
        list(references),
        key=lambda p: (p.primary_id() or "", p.title.casefold(), p.year or 0),
    )
    corpus = core_papers + ref_papers
    query_set = set(query_terms(query))

    counts: dict[str, int] = defaultdict(int)
    title_counts: dict[str, int] = defaultdict(int)
    doc_freq: dict[str, int] = defaultdict(int)

    for paper in corpus:
        seen: set[str] = set()
        for field, text, is_title in (
            ("title", paper.title, True),
            ("abstract", paper.abstract, False),
        ):
            tokens = _words(text)
            # Unigrams, skipping stopwords/single chars.
            for token in tokens:
                if token in _STOP:
                    continue
                counts[token] += 1
                if is_title:
                    title_counts[token] += 1
                seen.add(token)
            # Adjacent content-phrase bigrams (skip pairs across stopwords).
            if max_ngram >= 2:
                content = _content_tokens(text)
                for i in range(len(content) - 1):
                    phrase = f"{content[i]} {content[i + 1]}"
                    counts[phrase] += 1
                    if is_title:
                        title_counts[phrase] += 1
                    seen.add(phrase)
        for term in seen:
            doc_freq[term] += 1

    total_docs = len(corpus)
    terms: list[VocabularyTerm] = []
    for term, count in counts.items():
        papers_with = doc_freq.get(term, 0)
        coverage = papers_with / total_docs if total_docs else 0.0
        title_count = title_counts.get(term, 0)
        score = round((title_count * 2 + (count - title_count)) * coverage, 4)
        terms.append(
            VocabularyTerm(
                term=term,
                count=count,
                papers=papers_with,
                title_count=title_count,
                score=score,
                in_query=_is_in_query(term, query_set),
            )
        )
    terms.sort(key=lambda t: (-t.score, -t.count, t.term))
    return VocabularyReport(
        terms=tuple(terms[:top]),
        query=query,
        papers=len(core_papers),
        reference_papers=len(ref_papers),
    )
