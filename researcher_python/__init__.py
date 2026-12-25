"""researcher-python — one pipeline across arXiv, OpenAlex, Semantic Scholar, Crossref and PubMed.

Search several scholarly APIs with a single call, merge the results into one
:class:`~researcher_python.models.Paper` record per work, export them as JSON
or JSON Lines, and fetch a PDF when one is open.

    from researcher_python import search, to_json

    result = search("transformer attention")
    to_json(result.papers, "papers.json")

Nothing here performs network I/O at import time: sources are registered by
path and only imported when a source is actually asked for, so
``import researcher_python`` stays light and never pulls in ``arxiv``,
``habanero`` or ``Bio`` (see ``tests/test_docs.py``).  ``web_search`` reaches
structured *web* sources (Stack Overflow, later others) behind the separate
:mod:`researcher_python.web_sources` registry and :class:`WebResult` model.

Configuration comes from :func:`researcher_python.config.load_settings` and
the ``RESEARCHER_*`` environment variables documented in ``.env.example``.
"""

from __future__ import annotations

import logging

__version__ = "0.1.0"

from .citation import (
    CITATION_SORT_MODES,
    CITATION_SOURCES,
    CitationResult,
    citations,
    references,
    sort_citations,
)
from .config import ENV_KEYS, Settings, load_settings
from .download import DownloadResult, download_pdf
from .errors import (
    ConfigurationError,
    DownloadError,
    ExportError,
    NoPdfError,
    NotFoundError,
    RateLimitError,
    ResearcherError,
    SourceError,
    SourceUnavailableError,
    UnsupportedOperation,
    WorkspaceError,
)
from .export import (
    SCHEMA_VERSION,
    Envelope,
    from_json,
    from_jsonl,
    read_envelope,
    to_json,
    to_jsonl,
)
from .format import (
    bibtex_entry,
    bibtex_key,
    bibtex_key_map,
    bibtex_pairs,
    csl_item,
    render_bibtex,
    render_csl_json,
    render_ris,
    ris_entry,
    to_bibtex,
    to_csl_json,
    to_ris,
)
from .extract import extract_text, find_quotes, quote_snippets
from .notes import EXTRACTION_SECTIONS, render_extraction_template
from .outline import OUTLINE_KINDS, render_outline
from .format import (
    harvard_author_sort_key,
    harvard_citation,
    harvard_citation_entries,
    harvard_citation_map,
    harvard_entry,
    render_harvard,
    to_harvard,
)
from .matrix import (
    COMPOSITION_DIMENSIONS,
    LITERATURE_COLUMNS,
    column_names,
    composition_report,
    render_composition_markdown,
    matrix_row,
    matrix_rows,
    render_matrix_csv,
    render_matrix_markdown,
    render_synthesis_csv,
    render_synthesis_markdown,
    screen_summary,
    screening_report,
    synthesis_matrix,
    to_matrix_csv,
    to_matrix_markdown,
    to_synthesis_csv,
    to_synthesis_markdown,
)
from .models import (
    AGE_EXPONENT,
    SORT_MODES,
    TRIAGE_LABELS,
    Author,
    MergeOutcome,
    Paper,
    PaperIndex,
    PaperVersion,
    citations_per_year,
    dedupe,
    merge,
    merge_sets,
    sort_papers,
)
from .prisma import prisma_report, render_prisma_markdown
from .handoff import DEFAULT_LABELS, HANDOFF_SCHEMA_VERSION, build_handoff
from .work_types import (
    BIBLIOGRAPHY_SOURCE_TYPES,
    CANONICAL_WORK_TYPES,
    DEFAULT_SEARCH_EXCLUDE_TYPES,
    bibliography_source_type,
    normalize_work_type,
    resolve_types,
)
from .screening import (
    DEFAULT_EXCLUDED_TYPES,
    DEFAULT_PRESCREEN_RULES,
    LabelUpdate,
    PrescreenCriteria,
    PrescreenHit,
    PrescreenReport,
    UpdateOutcome,
    apply_updates,
    index_papers,
    prescreen,
)
from .snowball import (
    DIRECTIONS,
    Candidate,
    SnowballResult,
    normalize_direction,
    expand as snowball_expand,
)
from .relevance import (
    DEFAULT_MIN_SCORE,
    DEFAULT_TOP_RATIO,
    filter_by_score,
    query_terms,
    score_paper,
    score_papers,
)
from .query import (
    Concept,
    QueryPlan,
    boolean_query,
    flatten_terms,
    load_query_plan,
    parse_concept_flag,
    query_variants,
)
from .sources.base import SEARCH_FIELDS, SearchFilters
from .pipeline import PipelineResult, get, search
from .sources import DEFAULT_SOURCES, create_source, get_source_class, source_names
from .themes import (
    DEFAULT_DERIVED_THEMES,
    DEFAULT_MIN_THEME_PAPERS,
    Theme,
    ThemedSynthesis,
    derive_themes,
    load_themes_file,
    match_theme,
    parse_theme_flag,
    render_themed_csv,
    render_themed_markdown,
    themed_synthesis,
)
from .saturation import (
    DEFAULT_NEW_RATIO_THRESHOLD,
    RoundSummary,
    SaturationReport,
    render_saturation_markdown,
    round_summaries,
    saturation_report,
)
from .vocabulary import (
    DEFAULT_TOP_TERMS,
    VocabularyReport,
    VocabularyTerm,
    mine_vocabulary,
)
from .verify import (
    Mismatch,
    Reference,
    STATUSES,
    VerificationOutcome,
    VerificationReport,
    compare_reference,
    load_references,
    parse_bibtex,
    parse_ris,
    reference_from_identifier,
    reference_from_paper,
    resolve_reference,
    verify_reference,
    verify_references,
)
from .workspace import (
    LOG_JSONL,
    LOG_MD,
    META_FILE,
    RESULTS_FILE,
    WORKSPACE_SCHEMA_VERSION,
    SearchLog,
    SearchParams,
    Workspace,
    WorkspaceSearch,
    import_workspace,
    log_entry_for,
    parse_legacy_log,
    render_log_markdown,
    resolve_workspace_path,
)
from .web_sources import (
    DEFAULT_WEB_SOURCES,
    WEB_SOURCES,
    WebResult,
    WebSearchResult,
    WebSource,
    create_web_source,
    render_web_bibtex,
    render_web_csl_json,
    render_web_ris,
    web_bibtex_entry,
    web_bibtex_key,
    web_csl_item,
    web_search,
    web_source_names,
    web_to_bibtex,
    web_to_csl_json,
    web_to_ris,
)

# Library-safe default: attach a NullHandler so that importing the package
# never configures logging or emits output.  Call setup_logging() from the
# CLI entry-point (or your application) to attach real handlers.
logging.getLogger(__name__).addHandler(logging.NullHandler())

__all__ = [
    "__version__",
    # records
    "Author",
    "Paper",
    "PaperIndex",
    "PaperVersion",
    # configuration
    "ENV_KEYS",
    "Settings",
    "load_settings",
    # pipeline
    "DEFAULT_SOURCES",
    "PipelineResult",
    "AGE_EXPONENT",
    "SEARCH_FIELDS",
    "SORT_MODES",
    "SearchFilters",
    "citations_per_year",
    "TRIAGE_LABELS",
    "BIBLIOGRAPHY_SOURCE_TYPES",
    "CANONICAL_WORK_TYPES",
    "DEFAULT_SEARCH_EXCLUDE_TYPES",
    "bibliography_source_type",
    "MergeOutcome",
    "create_source",
    "dedupe",
    "get",
    "get_source_class",
    "merge",
    "merge_sets",
    "search",
    "sort_papers",
    "source_names",
    "normalize_work_type",
    "resolve_types",
    # screening primitives
    "DEFAULT_EXCLUDED_TYPES",
    "DEFAULT_PRESCREEN_RULES",
    "LabelUpdate",
    "PrescreenCriteria",
    "PrescreenHit",
    "PrescreenReport",
    "UpdateOutcome",
    "apply_updates",
    "index_papers",
    "prescreen",
    # snowballing
    "DIRECTIONS",
    "Candidate",
    "SnowballResult",
    "normalize_direction",
    "snowball_expand",
    # PRISMA
    "prisma_report",
    "render_prisma_markdown",
    # research handoff (paper-writing bundle)
    "DEFAULT_LABELS",
    "HANDOFF_SCHEMA_VERSION",
    "build_handoff",
    # workspace (state + provenance)
    "LOG_JSONL",
    "LOG_MD",
    "META_FILE",
    "RESULTS_FILE",
    "WORKSPACE_SCHEMA_VERSION",
    "SearchLog",
    "SearchParams",
    "Workspace",
    "WorkspaceSearch",
    "import_workspace",
    "log_entry_for",
    "parse_legacy_log",
    "render_log_markdown",
    "resolve_workspace_path",
    # citations
    "CITATION_SORT_MODES",
    "CITATION_SOURCES",
    "CitationResult",
    "citations",
    "references",
    "sort_citations",
    # export
    "SCHEMA_VERSION",
    "Envelope",
    "from_json",
    "from_jsonl",
    "read_envelope",
    "to_json",
    "to_jsonl",
    # format (bibliography)
    "bibtex_entry",
    "bibtex_key",
    "bibtex_key_map",
    "bibtex_pairs",
    "csl_item",
    "render_bibtex",
    "render_csl_json",
    "render_ris",
    "ris_entry",
    "to_bibtex",
    "to_csl_json",
    "to_ris",
    # format (Harvard — the coursework-required style)
    "harvard_author_sort_key",
    "harvard_citation",
    "harvard_citation_entries",
    "harvard_citation_map",
    "harvard_entry",
    "render_harvard",
    "to_harvard",
    # matrix (literature / synthesis matrices)
    "COMPOSITION_DIMENSIONS",
    "LITERATURE_COLUMNS",
    "column_names",
    "composition_report",
    "render_composition_markdown",
    "matrix_row",
    "matrix_rows",
    "render_matrix_csv",
    "render_matrix_markdown",
    "render_synthesis_csv",
    "render_synthesis_markdown",
    "screen_summary",
    "screening_report",
    "synthesis_matrix",
    "to_matrix_csv",
    "to_matrix_markdown",
    "to_synthesis_csv",
    "to_synthesis_markdown",
    # relevance (local cross-source scoring)
    "DEFAULT_MIN_SCORE",
    "DEFAULT_TOP_RATIO",
    "filter_by_score",
    "query_terms",
    "score_paper",
    "score_papers",
    # concept-group queries (OR within a concept, AND across concepts)
    "Concept",
    "QueryPlan",
    "boolean_query",
    "flatten_terms",
    "load_query_plan",
    "parse_concept_flag",
    "query_variants",
    # vocabulary mining (next-round keywords)
    "DEFAULT_TOP_TERMS",
    "VocabularyReport",
    "VocabularyTerm",
    "mine_vocabulary",
    # themed synthesis matrix (theme x source + synthesis column)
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
    # round delta / saturation signal
    "DEFAULT_NEW_RATIO_THRESHOLD",
    "RoundSummary",
    "SaturationReport",
    "render_saturation_markdown",
    "round_summaries",
    "saturation_report",
    # reference verification
    "Mismatch",
    "Reference",
    "VerificationOutcome",
    "VerificationReport",
    "STATUSES",
    "compare_reference",
    "load_references",
    "parse_bibtex",
    "parse_ris",
    "reference_from_identifier",
    "reference_from_paper",
    "resolve_reference",
    "verify_reference",
    "verify_references",
    # extract (PDF text and quotes)
    "extract_text",
    "find_quotes",
    "quote_snippets",
    # article extraction note template
    "EXTRACTION_SECTIONS",
    "render_extraction_template",
    # report outlines (literature review / proposal)
    "OUTLINE_KINDS",
    "render_outline",
    # download
    "DownloadResult",
    "download_pdf",
    # web sources (Q&A sites, forums)
    "DEFAULT_WEB_SOURCES",
    "WEB_SOURCES",
    "WebResult",
    "WebSearchResult",
    "WebSource",
    "create_web_source",
    "render_web_bibtex",
    "render_web_csl_json",
    "render_web_ris",
    "web_bibtex_entry",
    "web_bibtex_key",
    "web_csl_item",
    "web_search",
    "web_source_names",
    "web_to_bibtex",
    "web_to_csl_json",
    "web_to_ris",
    # errors
    "ConfigurationError",
    "DownloadError",
    "ExportError",
    "NoPdfError",
    "NotFoundError",
    "RateLimitError",
    "ResearcherError",
    "SourceError",
    "SourceUnavailableError",
    "UnsupportedOperation",
    "WorkspaceError",
]
