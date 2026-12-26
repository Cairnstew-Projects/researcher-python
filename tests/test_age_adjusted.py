"""Offline tests for age-adjusted citations in sort/filter/log."""

from __future__ import annotations

import json

import pytest

import researcher_python.mcp_server as mcp_mod
import researcher_python.pipeline as pipeline
import researcher_python.sources as registry
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError
from researcher_python.models import Paper, citations_per_year, sort_papers
from researcher_python.sources.base import Capabilities, Source
from researcher_python.workspace import SearchParams, Workspace

RESULTS: list[Paper] = []


class FakeSource(Source):
    name = "fake"
    capabilities = Capabilities(search=True, get=True)

    def search(self, query: str, *, limit: int | None = None, filters=None):
        return [p.copy() for p in RESULTS]

    def get(self, key: str) -> Paper:  # pragma: no cover
        raise NotImplementedError


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch):
    RESULTS.clear()
    monkeypatch.setitem(registry._REGISTRY, "fake", (__name__, "FakeSource"))
    monkeypatch.setattr(pipeline, "_sleep", lambda _s: None)
    yield
    RESULTS.clear()


def _p(**kwargs) -> Paper:
    defaults = dict(title="t", doi="10.1/a", citation_count=100, year=2020)
    defaults.update(kwargs)
    return Paper(**defaults)


def test_citations_per_year_formula_and_unknowns() -> None:
    paper = _p(citation_count=90, year=2020)
    assert citations_per_year(paper, as_of=2020) == 90.0  # age floored at 1
    assert citations_per_year(paper, as_of=2021) == 90.0
    assert citations_per_year(paper, as_of=2030) == pytest.approx(90 / (10 ** 0.9))
    assert citations_per_year(_p(citation_count=None), as_of=2030) is None
    assert citations_per_year(_p(year=None), as_of=2030) is None
    with pytest.raises(ValueError):
        citations_per_year(paper, as_of="2030")  # type: ignore[arg-type]


def test_sort_age_adjusted_with_fixed_as_of() -> None:
    old = _p(doi="10.1/old", citation_count=400, year=1992)
    new = _p(doi="10.1/new", citation_count=100, year=2023)
    unknown = _p(doi="10.1/u", citation_count=None, year=2020)
    sorted_papers = sort_papers([old, unknown, new], "age-adjusted", as_of=2026)
    assert [p.doi for p in sorted_papers] == ["10.1/new", "10.1/old", "10.1/u"]
    # Raw citation sort puts the old paper first; the age-adjusted view does not.
    raw = sort_papers([old, unknown, new], "citations")
    assert raw[0].doi == "10.1/old"


def test_pipeline_age_filter_keeps_unknown_and_records_as_of(fake) -> None:
    RESULTS[:] = [
        _p(title="high", doi="10.1/high", citation_count=100, year=2023),
        _p(title="low", doi="10.1/low", citation_count=2, year=2020),
        _p(title="unknown", doi="10.1/unknown", citation_count=None, year=2020),
    ]
    result = pipeline.search(
        "q",
        sources=["fake"],
        sort="age-adjusted",
        min_citations_per_year=10,
        as_of=2026,
        enrich=False,
    )
    assert {p.doi for p in result.papers} == {"10.1/high", "10.1/unknown"}
    assert result.dropped == 1
    assert result.as_of == 2026

    default_year = pipeline.search(
        "q", sources=["fake"], sort="age-adjusted", enrich=False
    )
    assert default_year.as_of is not None

    with pytest.raises(ConfigurationError):
        pipeline.search(
            "q", sources=["fake"], min_citations_per_year=0, enrich=False
        )
    for bad in (float("nan"), float("inf"), "lots", True, 10**400):
        with pytest.raises(ConfigurationError):
            pipeline.search(
                "q", sources=["fake"], min_citations_per_year=bad, enrich=False
            )
    with pytest.raises(ConfigurationError):
        pipeline.search("q", sources=["fake"], as_of=99, enrich=False)


def test_workspace_params_and_cli_round_trip(fake, tmp_path, capsys) -> None:
    RESULTS[:] = [_p(doi="10.1/high", citation_count=100, year=2023)]
    params = SearchParams(
        query="q", sources=("fake",), min_citations_per_year=5.0, as_of=2026
    )
    loaded = SearchParams.from_dict(params.to_dict())
    assert loaded.min_citations_per_year == 5.0
    assert loaded.as_of == 2026
    legacy = SearchParams.from_dict({"query": "q", "sources": ["fake"]})
    assert legacy.min_citations_per_year is None and legacy.as_of is None

    ws = Workspace(tmp_path / "ws", settings=Settings())
    outcome = ws.search(
        "q", sources=["fake"], min_citations_per_year=5, as_of=2026
    )
    assert outcome.params["min_citations_per_year"] == 5.0
    assert outcome.params["as_of"] == 2026

    code = main(
        [
            "search",
            "q",
            "--source",
            "fake",
            "--sort",
            "age-adjusted",
            "--min-citations-per-year",
            "10",
            "--as-of",
            "2026",
            "--format",
            "json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["meta"]["min_citations_per_year"] == 10.0
    assert payload["meta"]["as_of"] == 2026


def test_mcp_search_age_filter(fake, monkeypatch) -> None:
    RESULTS[:] = [
        _p(doi="10.1/high", citation_count=100, year=2023),
        _p(doi="10.1/low", citation_count=1, year=2020),
    ]
    mcp_mod._set_settings(Settings(max_results=10, retries=0))
    mcp_mod._set_workspace(None)
    mcp_mod._clear_page_cache()
    try:
        payload = mcp_mod._tool_search(
            "q",
            sources=["fake"],
            sort="age-adjusted",
            min_citations_per_year=5,
            as_of=2026,
        )
        assert payload["ok"] is True
        assert payload["kept"] == 1
        assert payload["as_of"] == 2026
        assert payload["min_citations_per_year"] == 5
    finally:
        mcp_mod._set_workspace(None)
        mcp_mod._set_settings(None)
        mcp_mod._clear_page_cache()
