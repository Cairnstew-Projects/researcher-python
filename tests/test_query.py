"""Offline tests for declarative concept-group queries (no network)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import researcher_python as rp
import researcher_python.mcp_server as mcp_mod
import researcher_python.pipeline as pipeline
import researcher_python.sources as registry
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError
from researcher_python.models import Paper
from researcher_python.query import (
    Concept,
    QueryPlan,
    boolean_query,
    flatten_terms,
    load_query_plan,
    parse_concept_flag,
    query_variants,
)
from researcher_python.sources.base import Capabilities, SearchFilters, Source
from researcher_python.workspace import SearchParams, Workspace

CALLS: list[tuple[str, str]] = []
RESULTS: dict[str, list[Paper]] = {}


class PlainSource(Source):
    name = "plain"
    capabilities = Capabilities(search=True, get=True)

    def search(self, query: str, *, limit: int | None = None, filters=None):
        CALLS.append((self.name, query))
        papers = RESULTS.get(self.name, [])
        return [p.copy() for p in papers[: (limit or len(papers))]]

    def get(self, key: str) -> Paper:  # pragma: no cover - unused
        raise NotImplementedError


class BoolSource(PlainSource):
    name = "bool"
    capabilities = Capabilities(search=True, get=True, boolean_query=True)


class OpenAlexBool(PlainSource):
    name = "openalex"


class ArxivBool(PlainSource):
    name = "arxiv"
    capabilities = Capabilities(search=True, get=True, boolean_query=True)


@pytest.fixture
def fakes(monkeypatch: pytest.MonkeyPatch):
    CALLS.clear()
    RESULTS.clear()
    monkeypatch.setitem(registry._REGISTRY, "plain", (__name__, "PlainSource"))
    monkeypatch.setitem(registry._REGISTRY, "bool", (__name__, "BoolSource"))
    monkeypatch.setitem(registry._REGISTRY, "arxiv", (__name__, "ArxivBool"))
    monkeypatch.setitem(registry._REGISTRY, "openalex", (__name__, "OpenAlexBool"))
    monkeypatch.setattr(pipeline, "_sleep", lambda _s: None)
    yield
    CALLS.clear()
    RESULTS.clear()


# -- pure query-plan logic --------------------------------------------------


def test_parse_concept_flag_splits_and_normalises() -> None:
    concept = parse_concept_flag(" agentic AI | autonomous agents | agentic AI ")
    assert concept.texts == ("agentic AI", "autonomous agents")
    with pytest.raises(ConfigurationError):
        parse_concept_flag("a||b")
    with pytest.raises(ConfigurationError):
        parse_concept_flag("   ")


def test_query_plan_round_trips_and_validates() -> None:
    plan = QueryPlan.from_concepts([["a", "b"], ["c"]], label="ab")
    data = plan.to_dict()
    assert data == {"label": "ab", "concepts": [["a", "b"], ["c"]]}
    assert QueryPlan.from_dict(data) == plan
    assert plan.query == "ab"
    assert QueryPlan.from_concepts([["a", "b"]]).query == '("a" OR "b")'
    with pytest.raises(ConfigurationError):
        QueryPlan.from_dict({"concepts": []})
    with pytest.raises(ConfigurationError):
        QueryPlan.from_dict({"concepts": [[""]]})
    with pytest.raises(ConfigurationError):
        Concept(("   ",))


def test_boolean_query_quotes_terms_and_preserves_wildcards() -> None:
    plan = QueryPlan.from_concepts(
        [["agentic AI", "autonomous agents"], ["vulnerab*", 'say "hi"']]
    )
    assert boolean_query(plan) == (
        '("agentic AI" OR "autonomous agents") AND '
        '("vulnerab*" OR "say \\"hi\\"")'
    )


def test_query_variants_are_deterministic_and_capped() -> None:
    plan = QueryPlan.from_concepts([["a", "b"], ["c", "d"]])
    assert query_variants(plan) == [("a", "c"), ("a", "d"), ("b", "c"), ("b", "d")]
    assert query_variants(plan) == query_variants(plan)
    with pytest.raises(ConfigurationError):
        query_variants(plan, max_variants=3)
    with pytest.raises(ConfigurationError):
        query_variants(plan, max_variants=0)


def test_flatten_terms_uses_scoring_terms_and_dedupes() -> None:
    plan = QueryPlan.from_concepts(
        [["agentic AI", "autonomous agents"], ["the security", "data poisoning"]]
    )
    terms = flatten_terms(plan)
    assert terms == ["agentic", "ai", "autonomous", "agents", "security", "data", "poisoning"]
    assert "or" not in terms and "the" not in terms


def test_load_query_plan_reads_json_and_reports_errors(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    path.write_text(json.dumps({"label": "x", "concepts": [["a", "b"]]}))
    assert load_query_plan(path).label == "x"
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(ConfigurationError):
        load_query_plan(bad)
    with pytest.raises(ConfigurationError):
        load_query_plan(tmp_path / "missing.json")


def test_public_exports_include_query_plan_surface() -> None:
    for name in (
        "Concept", "QueryPlan", "boolean_query", "flatten_terms",
        "load_query_plan", "parse_concept_flag", "query_variants",
    ):
        assert name in rp.__all__
        assert getattr(rp, name) is not None


# -- pipeline expansion -----------------------------------------------------


def _paper(title: str, doi: str) -> Paper:
    return Paper(title=title, doi=doi)


def test_pipeline_fans_out_to_plain_sources_and_union_merges(fakes) -> None:
    RESULTS["plain"] = [
        _paper("Alpha red", "10.1/a"),
        _paper("Beta red", "10.1/b"),
    ]
    plan = QueryPlan.from_concepts([["alpha", "beta"], ["red"]])
    # Plain source returns both papers for every variant; dedupe collapses.
    result = pipeline.search(plan, sources=["plain"], enrich=False)

    assert [c[1] for c in CALLS] == ["alpha red", "beta red"]
    assert {p.doi for p in result.papers} == {"10.1/a", "10.1/b"}
    assert result.query_plan == plan.to_dict()
    assert result.variants == [
        {
            "source": "plain",
            "mode": "fanout",
            "variants": [
                {"query": "alpha red", "terms": ["alpha", "red"], "returned": 2},
                {"query": "beta red", "terms": ["beta", "red"], "returned": 2},
            ],
        }
    ]
    # Scoring uses the flattened concept terms, never the boolean connective.
    assert result.terms == ["alpha", "beta", "red"]
    assert all(p.relevance is not None for p in result.papers)


def test_pipeline_pushes_boolean_query_to_capable_source(fakes) -> None:
    RESULTS["arxiv"] = [_paper("Agentic AI security", "10.1/x")]
    plan = QueryPlan.from_concepts([["agentic AI", "autonomous agents"], ["security"]])
    result = pipeline.search(plan, sources=["arxiv"], enrich=False)

    assert CALLS == [
        ("arxiv", '("agentic AI" OR "autonomous agents") AND ("security")')
    ]
    assert result.variants[0]["mode"] == "boolean"
    assert result.variants[0]["variants"][0]["returned"] == 1


def test_field_scoped_plan_fans_out_even_for_boolean_source(fakes) -> None:
    RESULTS["arxiv"] = [_paper("x", "10.1/x")]
    plan = QueryPlan.from_concepts([["alpha", "beta"], ["red"]])
    result = pipeline.search(
        plan,
        sources=["arxiv"],
        filters=SearchFilters(field="title"),
        enrich=False,
    )
    assert [c[1] for c in CALLS] == ["alpha red", "beta red"]
    assert result.variants[0]["mode"] == "fanout"


def test_boolean_query_capability_is_declared_for_arxiv_and_pubmed() -> None:
    assert rp.get_source_class("arxiv").capabilities.boolean_query is True
    assert rp.get_source_class("pubmed").capabilities.boolean_query is True
    assert rp.get_source_class("openalex").capabilities.boolean_query is False


def test_variant_cap_is_a_caller_error_before_any_search(fakes) -> None:
    plan = QueryPlan.from_concepts([["a", "b", "c"] for _ in range(4)])
    with pytest.raises(ConfigurationError):
        pipeline.search(plan, sources=["plain"], enrich=False)
    assert CALLS == []


# -- workspace persistence --------------------------------------------------


def test_workspace_persists_query_plan_and_expansion(tmp_path: Path) -> None:
    ws = Workspace(tmp_path / "ws", settings=Settings())
    plan = QueryPlan.from_concepts([["alpha", "beta"], ["red"]], label="ab")
    result = pipeline.PipelineResult(
        papers=[_paper("Alpha red", "10.1/a")],
        terms=flatten_terms(plan),
        query_plan=plan.to_dict(),
        variants=[{"source": "plain", "mode": "fanout", "variants": []}],
        by_source={"plain": 1},
    )
    ws.record_search(
        SearchParams(query=plan.query, query_plan=plan.to_dict(), sources=("plain",)),
        result,
    )
    entry = json.loads((ws.path / "search-log.jsonl").read_text().splitlines()[0])
    assert entry["params"]["query_plan"] == plan.to_dict()
    assert entry["outcome"]["variants"] == result.variants
    loaded = SearchParams.from_dict(entry["params"])
    assert loaded.query_plan == plan.to_dict()
    legacy = SearchParams.from_dict({"query": "q", "sources": ["plain"]})
    assert legacy.query_plan is None


# -- CLI surface ------------------------------------------------------------


@pytest.fixture
def cli_world(fakes, monkeypatch: pytest.MonkeyPatch):
    import researcher_python.cli as cli

    monkeypatch.setattr(cli, "load_settings", lambda: Settings(retries=0))
    RESULTS["plain"] = [_paper("Alpha red", "10.1/a")]
    yield


def test_cli_search_accepts_concept_flags_and_records_plan(
    cli_world, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        [
            "search",
            "--concept",
            "alpha|gamma",
            "--concept",
            "red",
            "--source",
            "plain",
            "--format",
            "json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["meta"]["query_plan"] == {
        "label": "",
        "concepts": [["alpha", "gamma"], ["red"]],
    }
    assert payload["meta"]["terms"] == ["alpha", "gamma", "red"]
    assert len(payload["meta"]["variants"]) == 1


def test_cli_search_accepts_query_file(
    cli_world, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps({"label": "label", "concepts": [["alpha", "gamma"], ["red"]]}))
    code = main(
        ["search", "--query-file", str(plan_file), "--source", "plain", "--format", "json"]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["meta"]["query"] == "label"
    assert payload["meta"]["query_plan"]["concepts"] == [["alpha", "gamma"], ["red"]]


@pytest.mark.parametrize(
    "argv",
    [
        ["search", "--source", "plain"],
        ["search", "q", "--concept", "a|b", "--source", "plain"],
        ["search", "--concept", "a||b", "--source", "plain"],
    ],
)
def test_cli_search_rejects_ambiguous_or_empty_query_input(
    cli_world, argv: list[str]
) -> None:
    assert main(argv) == 2


# -- MCP surface ------------------------------------------------------------


@pytest.fixture
def mcp_world(fakes, monkeypatch: pytest.MonkeyPatch):
    injected = Settings(max_results=10, retries=0)
    mcp_mod._set_settings(injected)
    mcp_mod._set_workspace(None)
    mcp_mod._clear_page_cache()
    RESULTS["plain"] = [_paper("Alpha red", "10.1/a")]
    yield
    mcp_mod._set_workspace(None)
    mcp_mod._set_settings(None)
    mcp_mod._clear_page_cache()


def test_mcp_search_accepts_concepts(mcp_world) -> None:
    payload = mcp_mod._tool_search(concepts=["alpha|gamma", "red"], sources=["plain"])
    assert payload["ok"] is True
    assert payload["query_plan"]["concepts"] == [["alpha", "gamma"], ["red"]]
    assert payload["terms"] == ["alpha", "gamma", "red"]
    assert payload["expansion"] == [{"source": "plain", "mode": "fanout", "variants": 2}]


def test_mcp_search_requires_exactly_one_of_query_or_concepts(mcp_world) -> None:
    both = mcp_mod._tool_search(query="x", concepts=["a|b"], sources=["plain"])
    assert both["ok"] is False and both["error"] == "ConfigurationError"
    neither = mcp_mod._tool_search(sources=["plain"])
    assert neither["ok"] is False and neither["error"] == "ConfigurationError"
