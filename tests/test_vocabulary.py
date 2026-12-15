"""Offline tests for vocabulary mining (pure + CLI + MCP report)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import researcher_python.mcp_server as mcp_mod
import researcher_python.vocabulary as vocabulary
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError
from researcher_python.export import to_json
from researcher_python.models import Paper
from researcher_python.vocabulary import mine_vocabulary


def _paper(title: str, abstract: str = "", doi: str = "", **kwargs) -> Paper:
    return Paper(title=title, abstract=abstract, doi=doi, **kwargs)


def test_mines_novel_and_known_terms_from_titles_and_abstracts() -> None:
    papers = [
        _paper(
            "Agentic artificial intelligence security",
            "Adversarial attacks and data poisoning threaten autonomous agents.",
            doi="10.1/a",
        ),
        _paper(
            "Autonomous agents under adversarial attack",
            "Data poisoning and reward hacking in agentic systems.",
            doi="10.1/b",
        ),
        _paper(
            "Reward hacking in reinforcement learning",
            "Autonomous agents exploit reward hacking; adversarial robustness matters.",
            doi="10.1/c",
        ),
    ]
    report = mine_vocabulary(papers, "agentic security", top=200)
    terms = {t.term: t for t in report.terms}
    assert "security" in terms and terms["security"].in_query is True
    assert "adversarial" in terms and terms["adversarial"].in_query is False
    assert "data poisoning" in terms  # bigram candidate
    assert "poisoning" in terms
    assert report.papers == 3
    assert [t.term for t in report.novel].count("security") == 0


def test_ranking_is_deterministic_and_title_weighted() -> None:
    papers = [
        _paper("Alpha beta", "gamma delta", doi="10.1/b"),
        _paper("Alpha alpha", "alpha gamma", doi="10.1/a"),
    ]
    forward = mine_vocabulary(papers, "alpha")
    backward = mine_vocabulary(list(reversed(papers)), "alpha")
    assert forward.terms == backward.terms
    terms = {t.term: t for t in forward.terms}
    assert terms["alpha"].count == 4
    assert terms["alpha"].title_count == 3
    assert terms["alpha"].score >= terms["gamma"].score


def test_report_serialisation_and_empty_input() -> None:
    report = mine_vocabulary([], "q")
    assert report.terms == ()
    payload = report.to_dict()
    assert payload["papers"] == 0 and payload["terms"] == []
    assert "| term | count |" in report.to_markdown()
    with pytest.raises(ConfigurationError):
        mine_vocabulary([], top=0)
    with pytest.raises(ConfigurationError):
        mine_vocabulary([], max_ngram=0)


def test_mcp_report_vocabulary_from_file(tmp_path: Path) -> None:
    path = tmp_path / "results.json"
    to_json(
        [
            _paper("Core topic", "novel candidate term", doi="10.1/c", label="core"),
            _paper("Discarded topic", "irrelevant jargon", doi="10.1/d", label="excluded"),
        ],
        path,
    )
    mcp_mod._set_settings(Settings(max_results=10, retries=0))
    try:
        payload = mcp_mod._tool_report("vocabulary", from_file=str(path))
        assert payload["ok"] is True
        assert payload["kind"] == "vocabulary"
        assert payload["count"] == 1  # default core only
        terms = {t["term"] for t in payload["terms"]}
        assert "novel" in terms
        assert "jargon" not in terms

        all_payload = mcp_mod._tool_report("vocabulary", from_file=str(path), label=[])
        assert all_payload["count"] == 2
        md = mcp_mod._tool_report("vocabulary", from_file=str(path), format="markdown")
        assert md["format"] == "markdown" and "| term |" in md["text"]
        bad = mcp_mod._tool_report("matrix", from_file=str(path), label=["core"])
        assert bad["ok"] is False
    finally:
        mcp_mod._set_settings(None)


def test_cli_vocabulary_from_file_with_labels(tmp_path, capsys) -> None:
    path = tmp_path / "results.json"
    to_json(
        [
            _paper("Agentic security", "adversarial poisoning", doi="10.1/a", label="core"),
            _paper("Other paper", "unrelated words", doi="10.1/b", label="general"),
        ],
        path,
    )
    code = main(["vocabulary", "--from-file", str(path), "--format", "json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["papers"] == 1
    assert payload["novel"]
    assert all(t["term"] != "unrelated" for t in payload["terms"])

    code = main(["vocabulary", "--from-file", str(path), "--all", "--format", "json"])
    assert code == 0
    all_payload = json.loads(capsys.readouterr().out)
    assert all_payload["papers"] == 2
    assert any(t["term"] == "unrelated" for t in all_payload["terms"])


def test_cli_vocabulary_references_expansion(tmp_path, capsys, monkeypatch) -> None:
    from researcher_python import citation
    from researcher_python.citation import CitationResult

    path = tmp_path / "results.json"
    to_json([_paper("Core paper", "method one", doi="10.1/a", label="core")], path)

    def fake_references(paper, **kwargs):
        return CitationResult(papers=[_paper("Reference title", "citedvocab unique")])

    monkeypatch.setattr(citation, "references", fake_references)
    code = main(
        ["vocabulary", "--from-file", str(path), "--references", "--format", "json"]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["reference_papers"] == 1
    assert any(t["term"] == "unique" for t in payload["terms"])
