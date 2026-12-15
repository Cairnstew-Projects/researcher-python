"""Offline tests for the bibliography composition report."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import researcher_python.mcp_server as mcp_mod
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ExportError
from researcher_python.export import to_json
from researcher_python.matrix import (
    COMPOSITION_DIMENSIONS,
    composition_report,
    render_composition_markdown,
)
from researcher_python.models import Paper
from researcher_python.work_types import (
    BIBLIOGRAPHY_SOURCE_TYPES,
    CANONICAL_WORK_TYPES,
    bibliography_source_type,
)


def _paper(**kwargs) -> Paper:
    defaults = dict(title="Paper", doi="10.1/a", work_type="article", year=2020)
    defaults.update(kwargs)
    return Paper(**defaults)


def test_bibliography_source_type_mapping_covers_every_canonical_type() -> None:
    categories = {bibliography_source_type(t) for t in CANONICAL_WORK_TYPES}
    assert categories <= set(BIBLIOGRAPHY_SOURCE_TYPES)
    assert bibliography_source_type("journal-article") == "journal"
    assert bibliography_source_type("proceedings-article") == "conference"
    assert bibliography_source_type("book-chapter") == "book"
    assert bibliography_source_type("trade journal") == "trade"
    assert bibliography_source_type("documentation") == "forum"
    assert bibliography_source_type("mystery") == "other"
    assert bibliography_source_type("") == "other"


def test_composition_counts_percentages_and_ordering() -> None:
    papers = [
        _paper(doi="10.1/a", work_type="article", venue="Journal of AI", year=2020),
        _paper(doi="10.1/b", work_type="article", venue="journal of ai", year=2020),
        _paper(
            doi="10.1/c",
            work_type="proceedings-article",
            venue="Conference X",
            year=2021,
            is_open_access=True,
            label="general",
        ),
        _paper(doi="10.1/d", work_type="mystery", venue="", year=None, label="excluded"),
    ]
    report = composition_report(
        papers, by=("category", "type", "venue", "year", "access", "label")
    )
    assert report["total"] == 4
    by = report["by"]
    category = by["category"]["buckets"]
    assert category["other"]["count"] == 1
    assert category["conference"]["count"] == 1
    assert category["journal"] == {"count": 2, "pct": 50.0}
    # Venue case variants fold into one bucket.
    venue = by["venue"]["buckets"]
    assert venue["Journal of AI"] == {"count": 2, "pct": 50.0}
    assert venue["unknown"]["count"] == 1
    assert by["year"]["buckets"]["unknown"]["count"] == 1
    assert by["type"]["buckets"]["unknown"]["count"] == 1
    access = by["access"]["buckets"]
    assert access["yes"]["count"] == 1 and access["no"]["count"] == 3
    assert by["label"]["buckets"]["unreviewed"]["count"] == 2
    # Every dimension's counts sum to total.
    for dimension in COMPOSITION_DIMENSIONS:
        payload = by[dimension]
        total = sum(b["count"] for b in payload["buckets"].values())
        if payload["other"]:
            total += payload["other"]["count"]
        assert total == 4
        assert round(sum(
            [b["pct"] for b in payload["buckets"].values()]
            + ([payload["other"]["pct"]] if payload["other"] else [])
        ), 0) == 100.0


def test_composition_top_caps_and_other_bucket() -> None:
    papers = [
        _paper(doi=f"10.1/{i}", venue=f"Venue {i}", work_type="article")
        for i in range(5)
    ]
    report = composition_report(papers, by=("venue",), top=2)
    payload = report["by"]["venue"]
    assert list(payload["buckets"]) == ["Venue 0", "Venue 1"]
    assert payload["other"] == {"count": 3, "pct": 60.0, "distinct": 3}


def test_composition_empty_and_errors() -> None:
    empty = composition_report([])
    assert empty["total"] == 0
    assert all(
        payload["total"] == 0 and payload["buckets"] == {}
        for payload in empty["by"].values()
    )
    with pytest.raises(ExportError):
        composition_report([], by=("nonsense",))
    with pytest.raises(ExportError):
        composition_report([], top=0)
    md = render_composition_markdown(
        composition_report([_paper(venue="A | B")], by=("venue",))
    )
    assert "| venue | A \\| B | 1 | 100.0 |" in md


def test_cli_summary_by_and_default_unchanged(tmp_path, capsys) -> None:
    results = tmp_path / "results.json"
    to_json(
        [
            _paper(doi="10.1/a", work_type="article", venue="J AI", label="core"),
            _paper(doi="10.1/b", work_type="book", venue="", label="general"),
        ],
        results,
    )
    code = main(["summary", "--from-file", str(results), "--format", "json"])
    assert code == 0
    assert json.loads(capsys.readouterr().out)["total"] == 2

    code = main(
        [
            "summary",
            "--from-file",
            str(results),
            "--by",
            "category,venue",
            "--top",
            "1",
            "--format",
            "json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["by"]["category"]["buckets"]["journal"]["count"] == 1
    assert payload["by"]["venue"]["other"]["count"] == 1

    code = main(
        ["summary", "--from-file", str(results), "--by", "category", "--format", "markdown"]
    )
    assert code == 0
    assert "| category | journal |" in capsys.readouterr().out

    code = main(["summary", "--from-file", str(results), "--by", "category", "--format", "table"])
    assert code == 0
    assert "DIMENSION" in capsys.readouterr().out

    assert main(["summary", "--from-file", str(results), "--by", "nope"]) == 2
    capsys.readouterr()


def test_mcp_report_screening_composition(tmp_path) -> None:
    results = tmp_path / "results.json"
    to_json([_paper(work_type="article", venue="J AI")], results)
    mcp_mod._set_settings(Settings(max_results=10, retries=0))
    try:
        payload = mcp_mod._tool_report(
            "screening", from_file=str(results), by=["category", "venue"]
        )
        assert payload["ok"] is True
        assert payload["composition"]["by"]["category"]["buckets"]["journal"]["count"] == 1
        default = mcp_mod._tool_report("screening", from_file=str(results))
        assert "composition" not in default
        bad = mcp_mod._tool_report("screening", from_file=str(results), by=["nope"])
        assert bad["ok"] is False
        bad_kind = mcp_mod._tool_report("matrix", from_file=str(results), by=["category"])
        assert bad_kind["ok"] is False
    finally:
        mcp_mod._set_settings(None)
