"""Fan one query out across sources, then merge, dedupe and sort.

The pipeline is the only layer that knows about *all five* sources.  It has
three jobs:

* **Isolate failure.**  Each source runs in its own worker; a source that is
  unconfigured, unwritten, rate-limited or broken contributes an entry to
  :attr:`PipelineResult.errors` and never aborts the others.  Constructing the
  source happens *inside* the worker, so ``ConfigurationError`` for a missing
  ``RESEARCHER_EMAIL`` is a per-source error rather than a run-ending one.
* **Rank fairly.**  Results are interleaved round-robin before
  :func:`models.dedupe` so one chatty source cannot occupy the whole list —
  which is what :func:`models.sort_papers` documents for ``relevance``.
* **Retry, once, here.**  Adapters never loop on failure (D8), so a
  ``RateLimitError`` is retried ``settings.retries`` *extra* times (default
  1, ``0`` disables retrying) with ``min(Retry-After or 2, 10)`` seconds
  between attempts.  :data:`_sleep` is a module-level indirection so tests
  never wait.
* **Score once, locally.**  Round-robin preserves each source's *order* but
  cannot compare it across sources, so every merged record is also scored
  against the query text by :mod:`researcher_python.relevance`.  The score is
  stamped on :attr:`~researcher_python.models.Paper.relevance` — available to
  ``sort="score"``, to the ``min_score`` floor, and to the Literature Matrix —
  and is counted in :attr:`PipelineResult.dropped` when filtered out.

``max_results`` is applied *per source* before merging; after dedupe the list
is deliberately not truncated, so a merge of five sources can exceed it.  A
``min_score`` floor is the opposite lever: it is applied *after* the merge, so
it is the way to cut a merged set back to the genuinely relevant records.
"""

from __future__ import annotations

import math
import time
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from . import _retry, enrich as enrichment, relevance
from .config import Settings
from .errors import (
    ConfigurationError,
    NotFoundError,
    ResearcherError,
    SourceError,
    UnsupportedOperation,
)
from .ids import is_arxiv_id, is_doi, is_isbn, is_pmid
from .models import (
    SORT_MODES,
    Paper,
    citations_per_year,
    dedupe,
    sort_papers,
)
from .query import (
    QueryPlan,
    boolean_query,
    flatten_terms,
    query_variants,
)
from .work_types import normalize_work_type
from .sources import DEFAULT_SOURCES, create_source, source_names
from .sources.base import SearchFilters

__all__ = ["PipelineResult", "get", "search"]

#: Upper bound on concurrent sources; each source still has its own RateGate.
_MAX_WORKERS = 8
#: Used as the ``source`` of an error that spans several sources.
_PIPELINE = "pipeline"

#: Indirection so tests can stub the wait instead of sleeping.
_sleep = time.sleep


@dataclass(slots=True)
class PipelineResult:
    """Outcome of one :func:`search` call."""

    #: Deduped, sorted papers.  Can exceed ``max_results`` after a merge.
    papers: list[Paper] = field(default_factory=list)
    #: Source name -> the error that stopped it.  Absent sources succeeded.
    errors: dict[str, ResearcherError] = field(default_factory=dict)
    #: Source name -> raw results it returned *before* dedupe (0 on failure).
    by_source: dict[str, int] = field(default_factory=dict)
    #: Records dropped by a ``min_score``/``top_ratio``/``min_citations`` floor.
    #: Reported so a thin result set is visibly *filtered* rather than
    #: mysteriously small.
    dropped: int = 0
    #: Records removed by the work-type policy, and a per-canonical-type
    #: breakdown.  Kept separate from ``dropped`` (which is the relevance and
    #: citation floor) so a PRISMA flow can reconcile identified -> kept without
    #: another silent gap.
    dropped_types: int = 0
    dropped_type_counts: dict[str, int] = field(default_factory=dict)
    #: The query terms each score was computed against (see
    #: :func:`researcher_python.relevance.query_terms`).
    terms: list[str] = field(default_factory=list)
    #: Why the result is empty, when the cause is guessable (a field-scoped
    #: AND match, or a citation floor).  Empty when there is nothing to explain.
    hint: str = ""
    #: Work records that carry more than one explicit version after the merge.
    versions_linked: int = 0
    #: Missing-count/abstract backfill report, or ``None`` when it was disabled.
    enrichment: enrichment.EnrichmentReport | None = None
    #: The declarative plan when a :class:`QueryPlan` was searched, else None.
    query_plan: dict[str, Any] | None = None
    #: Per-source expansion provenance for a plan: whether the source accepted
    #: the boolean string or was queried variant by variant, with hit counts.
    variants: list[dict[str, Any]] = field(default_factory=list)
    #: Resolved reference year used by age-adjusted sorting/filtering, when
    #: either was requested (so the result/log is explicitly reproducible).
    as_of: int | None = None


# ---------------------------------------------------------------------- #
# search
# ---------------------------------------------------------------------- #


def search(
    query: str | QueryPlan,
    sources: str | Sequence[str] | None = None,
    max_results: int | None = None,
    sort: str = "relevance",
    settings: Settings | None = None,
    filters: SearchFilters | None = None,
    min_score: float | None = None,
    top_ratio: float | None = None,
    *,
    field: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    venue: str | None = None,
    author: str | None = None,
    min_citations: int | None = None,
    min_citations_per_year: float | None = None,
    as_of: int | None = None,
    work_types: Sequence[str] | str | None = None,
    exclude_types: Sequence[str] | str | None = None,
    enrich: bool | None = None,
) -> PipelineResult:
    """Query several sources concurrently and return one merged result.

    ``filters`` (:class:`~researcher_python.sources.base.SearchFilters`) narrows
    every source by publication year and field scope, so a systematic search is
    stated once and applied uniformly — and can be written down and repeated.

    ``field``/``year_from``/``year_to``/``venue``/``author``/``min_citations``
    are **convenience keywords** for the common case, mirroring the CLI flags
    and the MCP tool.  ``field``/``year_from``/``year_to``/``venue``/``author``
    build the :class:`SearchFilters`; passing them *as well as* an explicit
    ``filters`` is a caller mistake and raises rather than silently letting one
    win.

    ``work_types``/``exclude_types`` are the work-type policy.  With neither,
    searches drop grants and standards (:data:`work_types.
    DEFAULT_SEARCH_EXCLUDE_TYPES`); an explicit ``work_types`` allow-list
    replaces that default, so ``work_types=["grant"]`` can find grants.
    ``exclude_types=()`` disables the default exclusions explicitly.  A record
    whose type is unknown is kept — see :func:`work_types.normalize_work_type`.

    ``enrich`` controls the OpenAlex missing-count/abstract backfill.  ``None``
    (the default) uses :attr:`Settings.enrich_citations`; it only runs when
    OpenAlex participated in the search, so an explicit ``sources=["pubmed"]``
    is not silently widened.  ``False`` disables it.

    ``min_citations`` drops records with fewer citations than the floor.  It is
    a crude *standing* proxy — a decade-old paper with 40 citations and a
    two-year-old paper with 40 are not comparable, which is why the Literature
    Matrix reports ``citations_per_year`` alongside it (lab03's caution about
    citation counts and age).  A record with an unknown citation count is
    **kept**, like an unknown year under a date filter, so grey literature is
    never hidden.

    ``min_score`` is a *local* relevance floor (0.0–1.0) applied after the
    merge, using :mod:`researcher_python.relevance`.  It exists because a
    source's own ranking is not comparable across sources, so a merged set
    otherwise contains whatever each source's weakest hits happened to be.
    ``None`` (the default) applies no floor and changes nothing.

    ``top_ratio`` is a *relative* floor (0.0–1.0): keep records scoring at
    least ``top_ratio × the best score``.  Prefer it for cutting a result set
    to its top tier — an absolute floor does not scale with query length, so on
    a six-term query a low ``min_score`` can remove nothing at all.

    Whatever any floor discards is counted in
    :attr:`PipelineResult.dropped` — never silently.

    ``query`` may also be a :class:`~researcher_python.query.QueryPlan` — a
    concept-group search (synonyms OR within a concept, concepts AND across).
    Sources declaring ``boolean_query`` receive the compiled boolean string;
    the rest are searched once per variant and union-merged.  The plan and
    per-source expansion are recorded on the result and in the workspace log.

    ``ConfigurationError`` is raised up front — for an unknown source name, an
    unknown ``sort``, an unknown search field, or an out-of-range floor —
    because those are caller mistakes, not source failures.  Everything a
    *source* does wrong lands in :attr:`PipelineResult.errors`.
    """
    settings = settings if settings is not None else Settings()
    names = _validate_sources(sources)
    if isinstance(query, QueryPlan):
        plan = query
        query_text = boolean_query(plan)
        plan_variants = query_variants(plan)
    elif isinstance(query, str):
        plan = None
        query_text = query
        plan_variants = []
    else:
        raise ConfigurationError(
            f"query must be a string or QueryPlan, got {type(query).__name__}"
        )
    if sort not in SORT_MODES:
        raise ConfigurationError(
            f"unknown sort {sort!r}; expected one of {', '.join(SORT_MODES)}"
        )
    filters = _resolve_filters(
        filters,
        field,
        year_from,
        year_to,
        work_types,
        exclude_types,
        venue=venue,
        author=author,
    )
    if min_citations is not None and (
        not isinstance(min_citations, int)
        or isinstance(min_citations, bool)
        or min_citations < 0
    ):
        raise ConfigurationError(
            f"min_citations must be a non-negative int, got {min_citations!r}"
        )
    if min_score is not None:
        min_score = _float_option(min_score, "min_score")
        if not 0.0 <= min_score <= 1.0:
            raise ConfigurationError(
                f"min_score must be between 0.0 and 1.0, got {min_score!r}"
            )
    if top_ratio is not None:
        top_ratio = _float_option(top_ratio, "top_ratio")
        if not 0.0 < top_ratio <= 1.0:
            raise ConfigurationError(
                f"top_ratio must be greater than 0.0 and at most 1.0, got {top_ratio!r}"
            )
    if min_citations_per_year is not None:
        min_citations_per_year = _float_option(
            min_citations_per_year, "min_citations_per_year"
        )
        if min_citations_per_year <= 0:
            raise ConfigurationError(
                f"min_citations_per_year must be positive, got {min_citations_per_year!r}"
            )
    if as_of is not None:
        if (
            isinstance(as_of, bool)
            or not isinstance(as_of, int)
            or not 1000 <= as_of <= 2999
        ):
            raise ConfigurationError(
                f"as_of must be a plausible year, got {as_of!r}"
            )

    resolved_as_of: int | None = as_of
    if (
        resolved_as_of is None
        and (sort == "age-adjusted" or min_citations_per_year is not None)
    ):
        resolved_as_of = date.today().year

    limit = settings.max_results if max_results is None else max(0, int(max_results))
    result = PipelineResult(
        query_plan=plan.to_dict() if plan is not None else None,
        as_of=resolved_as_of,
    )
    if limit == 0 or not query_text.strip() or not names:
        return result

    groups: dict[str, list[Paper]] = {}
    instances: dict[str, object] = {}
    workers = max(1, min(_MAX_WORKERS, len(names)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            name: pool.submit(
                _search_one,
                name,
                query_text,
                limit,
                settings,
                filters,
                plan=plan,
                variants=plan_variants,
            )
            for name in names
        }
        for name in names:
            try:
                papers, error, source, expansion = futures[name].result()
            except Exception as exc:  # pragma: no cover - _search_one never raises
                papers, error, source, expansion = [], SourceError(
                    name, f"{type(exc).__name__}: {exc}", cause=exc
                ), None, None
            groups[name] = papers
            if source is not None:
                instances[name] = source
            if expansion:
                result.variants.append(expansion)
            result.by_source[name] = len(papers)
            if error is not None:
                result.errors[name] = error

    merged = dedupe(_round_robin([groups[name] for name in names]))

    # Backfill missing metadata.  The same OpenAlex fetch harvests explicit
    # version locations, so a second dedupe pass is required: two records that
    # looked unrelated before enrichment may now share an arXiv DOI/location.
    run_enrich = settings.enrich_citations if enrich is None else bool(enrich)
    if run_enrich:
        source = instances.get("openalex")
        if source is None and enrich is True:
            # ``--enrich`` explicitly asks for the backfill even when OpenAlex
            # was not one of the requested search sources.
            try:
                source = create_source("openalex", settings)
            except ResearcherError as exc:
                result.enrichment = enrichment.EnrichmentReport(
                    skipped_reason="could not construct openalex",
                    errors=[f"{type(exc).__name__}: {exc}"],
                )
                source = None
        if result.enrichment is None:
            result.enrichment = enrichment.enrich_papers(merged, source)
        if result.enrichment.versions_added:
            merged = dedupe(merged)
    result.versions_linked = sum(1 for p in merged if len(p.versions) > 1)

    # The authoritative type filter runs after the merge: an adapter may not
    # know a type, and a merge can fill it from another source.  Counted apart
    # from the relevance floors so "identified" and "kept" reconcile.
    merged, result.dropped_type_counts = _filter_types(merged, filters)
    result.dropped_types = sum(result.dropped_type_counts.values())

    # Score every merged record against the query the caller actually typed.
    # Done unconditionally (it is pure string work) so a result file always
    # carries the score, and so `sort="score"` and `min_score` need no extra
    # pass by the caller.  For a QueryPlan the scored terms are the flattened
    # concept terms, not the literal boolean string.
    result.terms = (
        flatten_terms(plan) if plan is not None else relevance.query_terms(query_text)
    )
    relevance.score_papers(
        merged, query_text, _score_fields(filters), terms=result.terms
    )

    kept, result.dropped = relevance.filter_by_score(merged, min_score, top_ratio)
    if min_citations is not None:
        kept, low_cited = _filter_min_citations(kept, min_citations)
        result.dropped += low_cited
    if min_citations_per_year is not None:
        kept, low_rate = _filter_min_citations_per_year(
            kept, min_citations_per_year, resolved_as_of
        )
        result.dropped += low_rate
    result.papers = sort_papers(
        kept,
        sort,
        query=query_text if sort == "score" else None,
        as_of=resolved_as_of,
    )
    result.hint = _zero_result_hint(
        result,
        query_text,
        filters,
        min_citations,
        min_citations_per_year=min_citations_per_year,
    )
    return result


def _float_option(value: object, name: str) -> float:
    """Coerce a numeric search option to a finite float, or raise ConfigurationError."""
    if isinstance(value, bool):
        raise ConfigurationError(f"{name} must be a number, got {value!r}")
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ConfigurationError(f"{name} must be a number, got {value!r}") from exc
    if not math.isfinite(number):
        raise ConfigurationError(f"{name} must be a finite number, got {value!r}")
    return number


def _filter_types(
    papers: Iterable[Paper], filters: SearchFilters | None
) -> tuple[list[Paper], dict[str, int]]:
    """Split on the work-type policy, counting each removed canonical type."""
    items = list(papers)
    if filters is None or not (filters.types or filters.exclude_types):
        return items, {}
    kept: list[Paper] = []
    counts: dict[str, int] = {}
    for paper in items:
        if filters.type_ok(paper.work_type):
            kept.append(paper)
            continue
        canonical = normalize_work_type(paper.work_type) or "(unknown)"
        counts[canonical] = counts.get(canonical, 0) + 1
    return kept, counts


def _filter_min_citations(
    papers: Iterable[Paper], minimum: int
) -> tuple[list[Paper], int]:
    """Split on the citation floor; an unknown count is **kept**.

    Unknown is kept for the same reason an unknown year survives a date filter:
    the alternative hides exactly the grey literature a reader most needs to
    see and judge.
    """
    items = list(papers)
    kept = [
        p for p in items if p.citation_count is None or p.citation_count >= minimum
    ]
    return kept, len(items) - len(kept)


def _filter_min_citations_per_year(
    papers: Iterable[Paper], minimum: float, as_of: int | None
) -> tuple[list[Paper], int]:
    """Split on an age-adjusted citation floor; unknown inputs are kept."""
    items = list(papers)
    kept = []
    for paper in items:
        value = citations_per_year(paper, as_of=as_of)
        if value is None or value >= minimum:
            kept.append(paper)
    return kept, len(items) - len(kept)


def _zero_result_hint(
    result: PipelineResult,
    query: str,
    filters: SearchFilters | None,
    min_citations: int | None,
    *,
    min_citations_per_year: float | None = None,
) -> str:
    """Explain a *silently* empty result set, because the cause is guessable.

    A field-scoped search is an AND: ``field="title"`` means every query term
    must appear in the title, so a long keyword set legitimately matches
    nothing while returning no error.  That is exactly the trap lab01 describes
    — the title-match search is "tightly controlled" and "maybe too restricted"
    — so say so rather than leaving "0 papers" to mean nine different things.
    """
    if result.papers:
        return ""
    attempted = list(result.by_source)
    if attempted and len(result.errors) == len(attempted):
        # Every source failed: a transport/credential problem, not a query one.
        return ""
    field = getattr(filters, "field", "any") if filters else "any"
    terms = len(result.terms)
    if field in ("title", "abstract") and terms > 2:
        return (
            f"0 kept: field={field!r} requires ALL {terms} query terms in the "
            f"{field} (AND match). Try fewer terms, or field='any' to relax it "
            f"— a restrictive match returns fewer hits but more exact ones "
            f"(see lab01's title-match vs relaxed-search trade-off)."
        )
    if result.dropped_types:
        return (
            "0 kept: every retrieved record was removed by the work-type "
            "policy (default excludes are grant and standard; pass an explicit "
            "allow-list to keep one of them)."
        )
    if min_citations is not None:
        return (
            f"0 kept: every retrieved record had fewer than {min_citations} "
            f"citations. Lower min_citations, or drop it — citations relate to "
            f"a work's age, so a floor hides recent work."
        )
    if min_citations_per_year is not None:
        return (
            f"0 kept: every retrieved record had fewer than "
            f"{min_citations_per_year} age-adjusted citations per year. Lower "
            f"min_citations_per_year, or drop it."
        )
    return (
        "0 kept: the sources returned records but every one was filtered out "
        "by the relevance floors. Lower min_score/top_ratio."
    )


def _resolve_filters(
    filters: SearchFilters | None,
    field: str | None,
    year_from: int | None,
    year_to: int | None,
    work_types: Sequence[str] | str | None = None,
    exclude_types: Sequence[str] | str | None = None,
    *,
    venue: str | None = None,
    author: str | None = None,
) -> SearchFilters | None:
    """Build a :class:`SearchFilters` from the convenience keywords.

    ``filters`` and the keywords are two spellings of the same request, so
    giving both is ambiguous — raise instead of silently letting one win
    (that kind of silent precedence is how a search stops being reproducible).
    """
    if filters is not None:
        if (
            field is not None
            or year_from is not None
            or year_to is not None
            or venue is not None
            or author is not None
            or work_types is not None
            or exclude_types is not None
        ):
            raise ConfigurationError(
                "pass either filters=SearchFilters(...) or the convenience "
                "keywords (field=/year_from=/year_to=/venue=/author=/"
                "work_types=/exclude_types=), not both"
            )
        return filters
    try:
        # Even with no keywords, construct one: SearchFilters carries the
        # default grant/standard exclusion.  A bare None would silently opt a
        # library caller out of the search policy the CLI and MCP apply.
        return SearchFilters(
            year_from=year_from,
            year_to=year_to,
            field=field or "any",
            types=tuple(_as_type_tuple(work_types)),
            exclude_types=(
                None
                if exclude_types is None
                else tuple(_as_type_tuple(exclude_types))
            ),
            venue=venue or "",
            author=author or "",
        )
    except ValueError as exc:
        raise ConfigurationError(str(exc)) from exc


def _as_type_tuple(values: Sequence[str] | str | None) -> tuple[str, ...]:
    if values is None:
        return ()
    if isinstance(values, str):
        return (values,)
    return tuple(values)


def _score_fields(filters: SearchFilters | None) -> list[str] | None:
    """Which fields the relevance score should read, given the search scope.

    A search scoped to ``title`` returns only title-matching records; scoring
    those on title+abstract+keywords makes every one of them saturate at the
    same score, so the score stops carrying any ranking information and a
    relative floor can never cut anything.  Scoring on the scoped field keeps
    the distinctions the caller asked for.  ``any`` (or no scope) scores on
    every field, as before.
    """
    if filters is None:
        return None
    field = getattr(filters, "field", "any") or "any"
    if field == "title":
        return ["title"]
    if field == "abstract":
        return ["abstract", "title"]
    return None


def _search_one(
    name: str,
    query: str,
    limit: int,
    settings: Settings,
    filters: SearchFilters | None = None,
    *,
    plan: QueryPlan | None = None,
    variants: Sequence[tuple[str, ...]] = (),
) -> tuple[
    list[Paper], ResearcherError | None, object | None, dict[str, Any] | None
]:
    """Build and exercise one source; never raises, always reports.

    The constructed source is returned too: the pipeline keeps the OpenAlex
    instance for the enrichment pass rather than paying for a second session
    and rate gate.  ``expansion`` is the plan provenance for this source when
    a :class:`QueryPlan` was searched, else None.
    """
    try:
        source = create_source(name, settings)
    except ResearcherError as exc:
        # ConfigurationError (missing email), SourceUnavailableError, ...
        return [], exc, None, None
    except Exception as exc:
        return [], SourceError(name, f"{type(exc).__name__}: {exc}", cause=exc), None, None

    if not source.supports("search"):
        return [], UnsupportedOperation(f"source {name!r} has no 'search'"), source, None

    try:
        if plan is None:
            papers = list(
                _with_retry(
                    lambda: source.search(query, limit=limit, filters=filters), settings
                )
            )
            return papers, None, source, None

        field_scoped = filters is not None and filters.field != "any"
        if source.supports("boolean_query") and not field_scoped:
            papers = list(
                _with_retry(
                    lambda: source.search(query, limit=limit, filters=filters), settings
                )
            )
            expansion = {
                "source": name,
                "mode": "boolean",
                "variants": [
                    {
                        "query": query,
                        "terms": flatten_terms(plan),
                        "returned": len(papers),
                    }
                ],
            }
            return papers, None, source, expansion

        collected: list[Paper] = []
        variant_log: list[dict[str, Any]] = []
        for combo in variants:
            variant_query = " ".join(combo)
            batch = list(
                _with_retry(
                    lambda q=variant_query: source.search(
                        q, limit=limit, filters=filters
                    ),
                    settings,
                )
            )
            variant_log.append(
                {
                    "query": variant_query,
                    "terms": list(combo),
                    "returned": len(batch),
                }
            )
            collected.extend(batch)
        papers = dedupe(collected)[:limit]
        expansion = {
            "source": name,
            "mode": "fanout",
            "variants": variant_log,
        }
        return papers, None, source, expansion
    except ResearcherError as exc:
        return [], exc, source, None
    except Exception as exc:
        return [], SourceError(name, f"{type(exc).__name__}: {exc}", cause=exc), source, None


def _with_retry(operation, settings: Settings):
    """Run ``operation``, retrying only :class:`RateLimitError` (D8).

    ``settings.retries`` counts *extra* attempts after the first, so
    ``retries=0`` means a rate-limited source fails on its first call.  The
    loop lives in :mod:`researcher_python._retry` so the citation fan-out shares
    it; ``_sleep`` stays here as this module's test seam.
    """
    return _retry.with_retry(operation, settings, sleep=_sleep)


def _round_robin(groups: Iterable[list[Paper]]) -> list[Paper]:
    """Interleave sources so no single source dominates the merged order."""
    materialised = [list(g) for g in groups]
    out: list[Paper] = []
    for index in range(max((len(g) for g in materialised), default=0)):
        for group in materialised:
            if index < len(group):
                out.append(group[index])
    return out


# ---------------------------------------------------------------------- #
# get
# ---------------------------------------------------------------------- #


def get(
    identifier: str,
    source: str | None = None,
    settings: Settings | None = None,
) -> Paper:
    """Resolve one identifier, trying candidate sources in order.

    With ``source`` only that source is used.  Otherwise the identifier's type
    picks the candidates: DOI -> openalex, crossref, semantic_scholar;
    arXiv id -> arxiv, openalex; PMID -> pubmed; ISBN -> the book-capable
    sources (openalex, crossref); anything else -> the default source list.

    A :class:`~researcher_python.errors.NotFoundError` moves to the next
    candidate, as does any other failure — but the failures are remembered, so
    an exhausted list reports *why* every source said no instead of a bare
    "not found".
    """
    settings = settings if settings is not None else Settings()
    candidates = _candidates(identifier, source)

    failures: dict[str, ResearcherError] = {}
    only_not_found = True

    for name in candidates:
        try:
            candidate = create_source(name, settings)
        except ResearcherError as exc:
            failures[name] = exc
            only_not_found = False
            continue
        except Exception as exc:
            failures[name] = SourceError(name, f"{type(exc).__name__}: {exc}", cause=exc)
            only_not_found = False
            continue

        if not candidate.supports("get"):
            failures[name] = UnsupportedOperation(f"source {name!r} has no 'get'")
            only_not_found = False
            continue

        try:
            return candidate.get(identifier)
        except NotFoundError as exc:
            failures[name] = exc
        except ResearcherError as exc:
            failures[name] = exc
            only_not_found = False
        except Exception as exc:
            failures[name] = SourceError(name, f"{type(exc).__name__}: {exc}", cause=exc)
            only_not_found = False

    message = _aggregate(failures, only_not_found)
    if failures and only_not_found:
        raise NotFoundError(_PIPELINE, message)
    raise SourceError(_PIPELINE, message)


def _candidates(identifier: str, source: str | None) -> list[str]:
    if source is not None:
        names = [source]
        _validate_sources(names)
        return names

    text = str(identifier or "").strip()
    if is_doi(text):
        routed = ["openalex", "crossref", "semantic_scholar"]
    elif is_arxiv_id(text):
        routed = ["arxiv", "openalex"]
    elif is_pmid(text):
        routed = ["pubmed"]
    elif is_isbn(text):
        # Books carry an ISBN rather than a DOI; the two metadata sources that
        # index monographs and textbook records.
        routed = ["openalex", "crossref"]
    else:
        routed = list(DEFAULT_SOURCES)
    return _validate_sources(routed)


def _aggregate(failures: dict[str, ResearcherError], only_not_found: bool) -> str:
    joined = "; ".join(f"{name}: {exc}" for name, exc in failures.items())
    head = "no source has this record" if only_not_found else "every source failed"
    return f"{head} — {joined}" if joined else head


# ---------------------------------------------------------------------- #
# validation
# ---------------------------------------------------------------------- #


def _validate_sources(sources: str | Sequence[str] | None) -> list[str]:
    """Resolve and check source names; unknown ones raise ``ConfigurationError``."""
    if sources is None:
        return list(DEFAULT_SOURCES)
    requested = [sources] if isinstance(sources, str) else list(sources)
    known = source_names()
    resolved: list[str] = []
    for name in requested:
        if not isinstance(name, str) or name not in known:
            raise ConfigurationError(
                f"unknown source {name!r}; known sources: {', '.join(known)}"
            )
        if name not in resolved:
            resolved.append(name)
    return resolved
