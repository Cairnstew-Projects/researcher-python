"""Offline tests for in-text citations and report outline files."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import researcher_python.format as bib
import researcher_python.mcp_server as mcp_mod
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError
from researcher_python.export import to_json
from researcher_python.handoff import build_handoff
from researcher_python.models import Author, Paper
from researcher_python.outline import OUTLINE_KINDS, render_outline


def _paper(doi: str, title: str, *, year: int = 2020, author: str = "Smith, John") -> Paper:
    return Paper(
        doi=doi,
        title=title,
        year=year,
        authors=[Author(name=author)],
        work_type="journal-article",
        label="core",
    )


def test_harvard_citation_disambiguates_same_author_year_deterministically() -> None:
    later = _paper("10.1/b", "Zebra study")
    earlier = _paper("10.1/a", "Alpha study")
    other = _paper("10.1/c", "Other", author="Jones, Ada")
    entries = bib.harvard_citation_entries([later, earlier, other])
    by_key = {entry["key"]: entry for entry in entries}
    assert by_key["10.1/a"]["citation"] == "(Smith, 2020a)"
    assert by_key["10.1/b"]["citation"] == "(Smith, 2020b)"
    assert by_key["10.1/c"]["citation"] == "(Jones, 2020)"
    # Reordering the input does not change the assignment.
    reversed_entries = bib.harvard_citation_entries([other, earlier, later])
    assert {e["key"]: e["citation"] for e in reversed_entries} == {
        e["key"]: e["citation"] for e in entries
    }
    mapping = bib.harvard_citation_map([later, earlier])
    assert mapping == {"10.1/a": "(Smith, 2020a)", "10.1/b": "(Smith, 2020b)"}
    assert by_key["10.1/a"]["cite_key"] == bib.bibtex_key_map([later, earlier])["10.1/a"]


def test_render_outline_contains_structure_and_no_prose_citations() -> None:
    lit = render_outline("literature-review", topic="AI governance")
    for heading in (
        "## 1. Introduction",
        "## 2. Definition of the research problem",
        "## 3. States of the art",
        "### 3.1 Taxonomy of research issues and methods",
        "### 3.3 Critical discussion",
        "## 4. Conclusion",
    ):
        assert heading in lit
    assert "**Topic:** AI governance" in lit
    assert "(Author" not in lit

    proposal = render_outline("proposal", topic="Proposal X")
    for heading in (
        "## 1. Introduction",
        "## 2. Description of the project",
        "## 3. Literature review",
        "## 4. Project methods",
        "## 5. Project scheduling",
        "## 6. Project risk management",
        "## 7. References",
    ):
        assert heading in proposal
    assert "| Stage | Activities | Expected outcomes | Resources | Dependencies |" in proposal
    assert "| Risk | Likelihood | Impact | Mitigation | Contingency |" in proposal
    assert render_outline("proposal", topic="Proposal X") == proposal
    assert "| Stage |" not in render_outline("proposal", include_tables=False)
    with pytest.raises(ConfigurationError):
        render_outline("nope")
    assert OUTLINE_KINDS == ("literature-review", "proposal")


def test_cli_cite_filters_a_saved_set_by_label(tmp_path, capsys) -> None:
    results = tmp_path / "results.json"
    papers = [
        _paper("10.1/a", "Alpha study"),
        _paper("10.1/b", "Beta study", author="Jones, Ada"),
        _paper("10.1/c", "Excluded study", author="Brown, Bob"),
    ]
    papers[1].label_as("general")
    papers[2].label_as("excluded", "off topic")
    to_json(papers, results)

    code = main(
        [
            "cite",
            "--from-file",
            str(results),
            "--label",
            "core,general",
            "--format",
            "json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert set(payload["map"]) == {"10.1/a", "10.1/b"}
    assert "10.1/c" not in payload["map"]


def test_cli_cite_label_rejects_unknown_names_and_live_inputs(tmp_path, capsys) -> None:
    results = tmp_path / "results.json"
    to_json([_paper("10.1/a", "Alpha study")], results)

    assert (
        main(["cite", "--from-file", str(results), "--label", "maybe"]) == 2
    )
    assert "unknown triage label" in capsys.readouterr().err
    assert main(["cite", "10.1/a", "--label", "core"]) == 2
    assert "applies to --from-file or --workspace" in capsys.readouterr().err


def test_cli_cite_from_file_and_mcp_in_text(tmp_path, capsys) -> None:
    results = tmp_path / "results.json"
    papers = [
        _paper("10.1/a", "Alpha study"),
        _paper("10.1/b", "Zebra study"),
    ]
    to_json(papers, results)

    code = main(["cite", "--from-file", str(results), "--format", "json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["map"]["10.1/a"] == "(Smith, 2020a)"
    assert payload["map"]["10.1/b"] == "(Smith, 2020b)"
    assert len(payload["cite_map"]) == 2

    code = main(["cite", "--from-file", str(results), "--format", "markdown"])
    assert code == 0
    out = capsys.readouterr().out
    assert "| key | cite_key | citation |" in out
    assert "(Smith, 2020b)" in out

    mcp_mod._set_settings(Settings(max_results=10, retries=0))
    try:
        mcp = mcp_mod._tool_bibliography(from_file=str(results), in_text=True)
        assert mcp["ok"] is True and mcp["in_text"] is True
        assert mcp["citations"]["10.1/b"] == "(Smith, 2020b)"
        bad = mcp_mod._tool_bibliography(
            from_file=str(results), in_text=True, format="bibtex"
        )
        assert bad["ok"] is False
    finally:
        mcp_mod._set_settings(None)


def test_handoff_writes_optional_outlines(tmp_path) -> None:
    results = tmp_path / "results.json"
    to_json(
        [
            _paper("10.1/a", "Alpha study"),
            _paper("10.1/b", "Beta study", author="Jones, Ada"),
        ],
        results,
    )
    out = tmp_path / "bundle"
    receipt = build_handoff(
        results,
        out,
        labels=("core",),
        require_screening=True,
        include_prisma=False,
        include_outline="both",
    )
    assert receipt["files"]["outline_literature_review"] == "outline-literature-review.md"
    assert receipt["files"]["outline_proposal"] == "outline-proposal.md"
    assert "## 4. Conclusion" in (out / "outline-literature-review.md").read_text()
    assert "## 6. Project risk management" in (out / "outline-proposal.md").read_text()
    manifest = json.loads((out / "handoff.json").read_text())
    assert manifest["files"]["outline_proposal"] == "outline-proposal.md"

    out2 = tmp_path / "bundle2"
    receipt2 = build_handoff(
        results,
        out2,
        labels=("core",),
        include_prisma=False,
        include_outline="proposal",
    )
    assert receipt2["files"]["outline"] == "outline.md"
    assert (out2 / "outline.md").is_file()

    out3 = tmp_path / "bundle3"
    build_handoff(
        results, out3, labels=("core",), include_prisma=False
    )
    assert "outline" not in json.loads((out3 / "handoff.json").read_text())["files"]
    with pytest.raises(ConfigurationError):
        build_handoff(
            results,
            tmp_path / "bad",
            labels=("core",),
            include_prisma=False,
            include_outline="nope",
        )
