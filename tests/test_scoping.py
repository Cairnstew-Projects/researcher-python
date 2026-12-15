"""Venue and author scoping across filters, adapters, pipeline, CLI and MCP."""

from __future__ import annotations

import json

import pytest

import researcher_python.cli as cli
import researcher_python.mcp_server as mcp_mod
import researcher_python.pipeline as pipeline
import researcher_python.sources as registry
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError
from researcher_python.models import Author, Paper
from researcher_python.sources.base import (
    Capabilities,
    SearchFilters,
    Source,
    apply_filters,
    matches_filters,
)
from researcher_python.workspace import SearchParams, Workspace

SEEN_FILTERS: list[object] = []


class ScopedSource(Source):
    name = "scoped"
    capabilities = Capabilities(search=True, get=True)

    def search(self, query: str, *, limit: int | None = None, filters=None):
        SEEN_FILTERS.append(filters)
        return [
            Paper(
                title="Agents in society",
                doi="10.1/a",
                venue="Journal of AI",
                authors=[Author(name="Ada Lovelace")],
                year=2020,
            ).copy()
        ]

    def get(self, key: str) -> Paper:  # pragma: no cover - unused
        raise NotImplementedError


def _paper(
    *,
    venue: str = "",
    authors: list[Author] | None = None,
    title: str = "AI agents",
    year: int | None = 2020,
) -> Paper:
    return Paper(
        title=title,
        venue=venue,
        authors=list(authors or []),
        year=year,
    )


# -- SearchFilters ----------------------------------------------------------


def test_venue_and_author_fields_normalise_and_activate() -> None:
    filters = SearchFilters(venue="  Journal   of AI ", author="  Ada Lovelace ")
    assert filters.venue == "Journal of AI"
    assert filters.author == "Ada Lovelace"
    assert filters.active is True
    with pytest.raises(ValueError, match="venue must be a string"):
        SearchFilters(venue=123)  # type: ignore[arg-type]


def test_venue_matches_case_and_punctuation_insensitively() -> None:
    filters = SearchFilters(venue="journal of ai")
    assert filters.venue_ok("Journal of AI") is True
    assert filters.venue_ok("AI: Journal of AI") is True
    assert filters.venue_ok("Journal of Medicine") is False


def test_author_matches_any_author_and_keeps_unknown() -> None:
    filters = SearchFilters(author="lovelace")
    assert filters.author_ok([Author(name="Ada Lovelace")]) is True
    assert filters.author_ok([Author(name="Alan Turing"), Author(name="Ada Lovelace")]) is True
    assert filters.author_ok([Author(name="Alan Turing")]) is False
    # Unknown venue/author lists pass, same rule as an unknown year.
    assert filters.venue_ok("") is True
    assert filters.author_ok([]) is True
    assert filters.venue_ok(None) is True


def test_matches_filters_combines_scope_with_field_and_year() -> None:
    filters = SearchFilters(
        venue="Journal of AI", author="Lovelace", field="title", year_from=2019
    )
    paper = _paper(venue="Journal of AI", authors=[Author(name="Ada Lovelace")])
    assert matches_filters(paper, filters, "agents") is True
    assert matches_filters(paper, SearchFilters(venue="Other"), "agents") is False
    assert matches_filters(paper, SearchFilters(author="Turing"), "agents") is False
    assert matches_filters(paper, SearchFilters(year_from=2021), "agents") is False


def test_apply_filters_drops_wrong_venue() -> None:
    papers = [
        _paper(venue="Journal of AI"),
        _paper(venue="Journal of Medicine"),
    ]
    kept = apply_filters(papers, SearchFilters(venue="journal of ai"))
    assert [p.venue for p in kept] == ["Journal of AI"]


# -- adapter translation ----------------------------------------------------


def test_openalex_pushes_venue_and_author_filters(monkeypatch) -> None:
    from researcher_python.sources.openalex_source import OpenAlexSource

    calls: list[dict] = []

    def fake_works(self, params):
        calls.append(params)
        return []

    monkeypatch.setattr(OpenAlexSource, "_works", fake_works)
    monkeypatch.setattr(
        OpenAlexSource, "_gate", type("G", (), {"wait": lambda self: 0})(), raising=False
    )
    OpenAlexSource().search(
        "agents", limit=5, filters=SearchFilters(venue="Journal of AI", author="Lovelace")
    )
    expression = calls[0]["filter"]
    assert "primary_location.source.display_name.search:Journal of AI" in expression
    assert "raw_author_name.search:Lovelace" in expression


def test_crossref_pushes_venue_and_author_query_keys(monkeypatch) -> None:
    from researcher_python.sources.crossref_source import CrossrefSource

    calls: list[dict] = []

    def fake_payload(self, **kwargs):
        calls.append(kwargs)
        return {"items": []}

    monkeypatch.setattr(CrossrefSource, "_payload", fake_payload)
    monkeypatch.setattr(
        CrossrefSource, "_gate", type("G", (), {"wait": lambda self: 0})(), raising=False
    )
    CrossrefSource().search(
        "agents", limit=5, filters=SearchFilters(venue="Journal of AI", author="Lovelace")
    )
    assert calls[0]["query_container_title"] == "Journal of AI"
    assert calls[0]["query_author"] == "Lovelace"


def test_pubmed_appends_journal_and_author_clauses(monkeypatch) -> None:
    from researcher_python.sources.pubmed_source import PubMedSource

    seen: list[str] = []

    monkeypatch.setattr(
        PubMedSource, "_esearch", lambda self, term, retmax: seen.append(term) or []
    )
    monkeypatch.setattr(
        PubMedSource, "_gate", type("G", (), {"wait": lambda self: 0})(), raising=False
    )
    PubMedSource(settings=Settings(email="tester@example.com")).search(
        "agents",
        limit=5,
        filters=SearchFilters(venue="Journal of AI", author="Lovelace"),
    )
    assert '(agents) AND "Journal of AI"[jour]' in seen[0]
    assert '"Lovelace"[au]' in seen[0]


def test_arxiv_appends_author_scope(monkeypatch) -> None:
    from researcher_python.sources.arxiv_source import ArxivSource

    seen: list[dict] = []

    monkeypatch.setattr(
        ArxivSource, "_search", lambda self, **kwargs: seen.append(kwargs) or []
    )
    ArxivSource().search("agents", limit=5, filters=SearchFilters(author="Lovelace"))
    assert seen[0]["query"] == 'agents AND au:"Lovelace"'


# -- pipeline / workspace / CLI / MCP --------------------------------------


@pytest.fixture
def scoped(monkeypatch: pytest.MonkeyPatch):
    SEEN_FILTERS.clear()
    monkeypatch.setitem(registry._REGISTRY, "scoped", (__name__, "ScopedSource"))
    monkeypatch.setattr(pipeline, "_sleep", lambda _s: None)
    yield
    SEEN_FILTERS.clear()


def test_pipeline_forwards_venue_author_convenience_keywords(scoped) -> None:
    result = pipeline.search(
        "agents", sources=["scoped"], venue="Journal of AI", author="Lovelace", enrich=False
    )
    assert len(result.papers) == 1
    filters = SEEN_FILTERS[0]
    assert filters.venue == "Journal of AI"
    assert filters.author == "Lovelace"


def test_pipeline_rejects_keywords_with_explicit_filters(scoped) -> None:
    with pytest.raises(ConfigurationError):
        pipeline.search(
            "agents",
            sources=["scoped"],
            filters=SearchFilters(),
            venue="Journal of AI",
        )


def test_workspace_params_round_trip_scoping(tmp_path, scoped) -> None:
    params = SearchParams(
        query="q", sources=("scoped",), venue="Journal of AI", author="Lovelace"
    )
    loaded = SearchParams.from_dict(params.to_dict())
    assert loaded.venue == "Journal of AI"
    assert loaded.author == "Lovelace"
    legacy = SearchParams.from_dict({"query": "q", "sources": ["scoped"]})
    assert legacy.venue == "" and legacy.author == ""

    ws = Workspace(tmp_path / "ws", settings=Settings())
    outcome = ws.search("agents", sources=["scoped"], venue="Journal of AI")
    assert outcome.total == 1
    assert outcome.params["venue"] == "Journal of AI"


def test_cli_search_accepts_venue_and_author_flags(
    scoped, monkeypatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "load_settings", lambda: Settings(retries=0))
    code = main(
        [
            "search",
            "agents",
            "--source",
            "scoped",
            "--venue",
            "Journal of AI",
            "--author",
            "Lovelace",
            "--format",
            "json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["meta"]["venue"] == "Journal of AI"
    assert payload["meta"]["author"] == "Lovelace"
    assert SEEN_FILTERS[0].venue == "Journal of AI"


def test_mcp_search_accepts_venue_and_author(scoped, monkeypatch) -> None:
    injected = Settings(max_results=10, retries=0)
    mcp_mod._set_settings(injected)
    mcp_mod._set_workspace(None)
    mcp_mod._clear_page_cache()
    try:
        payload = mcp_mod._tool_search(
            "agents", sources=["scoped"], venue="Journal of AI", author="Lovelace"
        )
        assert payload["ok"] is True
        assert payload["filters"]["venue"] == "Journal of AI"
        assert payload["filters"]["author"] == "Lovelace"
    finally:
        mcp_mod._set_workspace(None)
        mcp_mod._set_settings(None)
        mcp_mod._clear_page_cache()
