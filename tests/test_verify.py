"""Offline tests for reference verification."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import researcher_python.mcp_server as mcp_mod
import researcher_python.pipeline as pipeline
import researcher_python.verify as verify
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError, NotFoundError, SourceError
from researcher_python.export import to_json
from researcher_python.format import (
    bibtex_entry,
    render_bibtex,
    render_csl_json,
    render_ris,
)
from researcher_python.models import Author, Paper
from researcher_python.pipeline import PipelineResult
from researcher_python.verify import (
    Reference,
    compare_reference,
    load_references,
    parse_bibtex,
    parse_ris,
)


def _paper(**kwargs) -> Paper:
    defaults = dict(
        title="Agentic AI security",
        doi="10.1000/XYZ",
        year=2024,
        authors=[Author(name="Ada Lovelace")],
        venue="Journal of AI",
        work_type="journal-article",
    )
    defaults.update(kwargs)
    return Paper(**defaults)


# -- BibTeX parsing ---------------------------------------------------------


def test_parse_bibtex_reads_generated_entries() -> None:
    paper = _paper(
        title="Agentic AI {security} in practice",
        arxiv_id="2401.00001",
        authors=[Author(name="Lovelace, Ada"), Author(name="Alan Turing")],
    )
    refs = parse_bibtex(render_bibtex([paper]))
    assert len(refs) == 1
    ref = refs[0]
    assert ref.doi == "10.1000/xyz"
    assert ref.arxiv_id == "2401.00001"
    assert ref.title == "Agentic AI security in practice"
    assert ref.year == 2024
    assert ref.authors == ("Lovelace, Ada", "Turing, Alan")
    assert ref.venue == "Journal of AI"


def test_parse_bibtex_handles_quotes_bare_values_and_comments() -> None:
    text = """
    @comment{ignored}
    @article{smith2020,
      title = "A {quoted} title",
      author = {Smith, John and Doe, Jane},
      journal = {Nature},
      year = 2020,
      doi = {10.1000/AbC}
    }
    """
    refs = parse_bibtex(text)
    assert len(refs) == 1
    ref = refs[0]
    assert ref.key == "smith2020"
    assert ref.title == "A quoted title"
    assert ref.authors == ("Smith, John", "Doe, Jane")
    assert ref.year == 2020
    assert ref.doi == "10.1000/abc"


def test_parse_bibtex_rejects_unbalanced_braces() -> None:
    with pytest.raises(ConfigurationError):
        parse_bibtex("@article{key, title={unclosed}")


def test_parse_ris_reads_generated_and_continued_entries() -> None:
    paper = _paper(
        title="Agentic AI security",
        arxiv_id="2401.00001",
        authors=[Author(name="Lovelace, Ada"), Author(name="Alan Turing")],
    )
    refs = parse_ris(render_ris([paper]))
    assert len(refs) == 1
    ref = refs[0]
    assert ref.doi == "10.1000/xyz"
    assert ref.arxiv_id == "2401.00001"
    assert ref.title == "Agentic AI security"
    assert ref.year == 2024
    assert ref.authors == ("Lovelace, Ada", "Turing, Alan")
    assert ref.venue == "Journal of AI"

    text = """TY  - JOUR
ID  - smith2020
TI  - A very long
      title continued
AU  - Smith, John
AU  - Doe, Jane
PY  - 2020/05/01/
JO  - Nature
DO  - 10.1000/AbC
AN  - arXiv:2401.00001v2
SN  - 978-0-306-40615-7
ER  - 
"""
    refs = parse_ris(text)
    assert len(refs) == 1
    ref = refs[0]
    assert ref.key == "smith2020"
    assert ref.title == "A very long title continued"
    assert ref.authors == ("Smith, John", "Doe, Jane")
    assert ref.year == 2020
    assert ref.doi == "10.1000/abc"
    assert ref.arxiv_id == "2401.00001"
    assert ref.isbn == "9780306406157"
    assert ref.venue == "Nature"


def test_load_references_reads_ris_export(tmp_path: Path) -> None:
    paper = _paper()
    ris = tmp_path / "refs.ris"
    ris.write_text(render_ris([paper]), encoding="utf-8")
    refs = load_references(ris)
    assert len(refs) == 1
    assert refs[0].doi == "10.1000/xyz"
    assert refs[0].title == paper.title
    assert compare_reference(refs[0], paper) == []


def test_load_references_supports_bib_json_jsonl_and_reports_unsupported(
    tmp_path: Path,
) -> None:
    paper = _paper()
    bib = tmp_path / "refs.bib"
    bib.write_text(bibtex_entry(paper), encoding="utf-8")
    assert load_references(bib)[0].doi == "10.1000/xyz"

    json_file = tmp_path / "refs.json"
    to_json([paper], json_file)
    assert load_references(json_file)[0].title == paper.title

    jsonl = tmp_path / "refs.jsonl"
    jsonl.write_text(json.dumps(paper.to_dict()) + "\n", encoding="utf-8")
    assert load_references(jsonl)[0].doi == "10.1000/xyz"

    bad = tmp_path / "refs.txt"
    bad.write_text("x")
    with pytest.raises(ConfigurationError):
        load_references(bad)
    with pytest.raises(ConfigurationError):
        load_references(tmp_path / "missing.bib")


def test_load_references_reads_exported_csl_json_and_paper_arrays(
    tmp_path: Path,
) -> None:
    paper = _paper()
    csl = tmp_path / "refs.csl.json"
    csl.write_text(render_csl_json([paper]), encoding="utf-8")
    refs = load_references(csl)
    assert len(refs) == 1
    ref = refs[0]
    assert ref.key == "10.1000/XYZ"
    assert ref.doi == "10.1000/xyz"
    assert ref.title == paper.title
    assert ref.year == 2024
    assert ref.authors == ("Lovelace, Ada",)
    assert ref.venue == "Journal of AI"
    assert compare_reference(ref, paper) == []

    papers = tmp_path / "papers.json"
    papers.write_text(json.dumps([paper.to_dict()]), encoding="utf-8")
    assert load_references(papers)[0].doi == "10.1000/xyz"

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(["not an object"]), encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_references(bad)

    bad_paper = tmp_path / "bad-papers.json"
    bad_paper.write_text(
        json.dumps([{"sources": [], "categories": 5}]), encoding="utf-8"
    )
    with pytest.raises(ConfigurationError):
        load_references(bad_paper)


def test_cli_verify_accepts_csl_json_export(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    paper = _paper()
    _setup_mock(monkeypatch, get=paper)
    csl = tmp_path / "refs.csl.json"
    csl.write_text(render_csl_json([paper]), encoding="utf-8")
    assert main(["verify", "--from-file", str(csl), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["verified"] == 1


def test_cli_verify_accepts_ris_export(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    paper = _paper()
    _setup_mock(monkeypatch, get=paper)
    ris = tmp_path / "refs.ris"
    ris.write_text(render_ris([paper]), encoding="utf-8")
    assert main(["verify", "--from-file", str(ris), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["verified"] == 1


# -- comparison -------------------------------------------------------------


def test_compare_reference_verified_and_missing_fields_skipped() -> None:
    paper = _paper()
    ref = Reference(key="k", doi="10.1000/xyz", title=paper.title, year=2024,
                    authors=("Lovelace, Ada",))
    assert compare_reference(ref, paper) == []
    sparse = Reference(key="k")  # no fields to compare
    assert compare_reference(sparse, paper) == []


def test_compare_reference_reports_metadata_mismatches() -> None:
    paper = _paper()
    ref = Reference(
        key="k",
        doi="10.1000/other",
        title="A completely different title",
        year=2019,
        authors=("Turing, Alan",),
    )
    mismatches = {m.field: m for m in compare_reference(ref, paper)}
    assert set(mismatches) == {"doi", "title", "year", "author"}
    assert mismatches["year"].expected == "2019"
    assert mismatches["year"].found == "2024"


def test_doi_comparison_is_case_insensitive_and_title_fuzzy() -> None:
    paper = _paper(doi="10.1000/XYZ")
    ref = Reference(
        key="k",
        doi="10.1000/xyz",
        title="Agentic AI Security",
        year=2024,
        authors=("Ada Lovelace",),
    )
    assert compare_reference(ref, paper) == []


# -- resolution / verification ---------------------------------------------


def _setup_mock(monkeypatch, *, get=None, search=None, search_error=None):
    def fake_get(identifier, **kwargs):
        if isinstance(get, Exception):
            raise get
        if get is None:
            raise NotFoundError("openalex", "nope")
        return get

    def fake_search(query, **kwargs):
        if search_error is not None:
            raise search_error
        return search

    monkeypatch.setattr(pipeline, "get", fake_get)
    monkeypatch.setattr(pipeline, "search", fake_search)


def test_verify_reference_uses_identifier_first(monkeypatch) -> None:
    paper = _paper()
    _setup_mock(monkeypatch, get=paper)
    outcome = verify.verify_reference(
        Reference(key="k", doi="10.1000/xyz", title=paper.title, year=2024),
        settings=Settings(),
    )
    assert outcome.status == "verified"
    assert outcome.paper is paper


def test_verify_reference_falls_back_to_title_search(monkeypatch) -> None:
    paper = _paper()
    _setup_mock(
        monkeypatch,
        get=NotFoundError("openalex", "missing"),
        search=PipelineResult(papers=[paper], by_source={"openalex": 1}),
    )
    outcome = verify.verify_reference(
        Reference(key="k", title="Agentic AI security"), settings=Settings()
    )
    assert outcome.status == "verified"


def test_verify_reference_not_found_vs_source_error(monkeypatch) -> None:
    _setup_mock(
        monkeypatch,
        get=NotFoundError("openalex", "missing"),
        search=PipelineResult(papers=[], by_source={"openalex": 0}),
    )
    not_found = verify.verify_reference(
        Reference(key="k", title="Nothing"), settings=Settings()
    )
    assert not_found.status == "not-found"

    error = SourceError("openalex", "boom")
    _setup_mock(
        monkeypatch,
        get=error,
        search=PipelineResult(
            papers=[],
            by_source={"openalex": 0},
            errors={"openalex": SourceError("openalex", "boom")},
        ),
    )
    failed = verify.verify_reference(
        Reference(key="k", title="Nothing"), settings=Settings()
    )
    assert failed.status == "source-error"
    assert "boom" in failed.error


def test_verify_reference_unverifiable_and_mismatch(monkeypatch) -> None:
    assert verify.verify_reference(Reference(key="k")).status == "unverifiable"
    _setup_mock(monkeypatch, get=_paper())
    outcome = verify.verify_reference(
        Reference(key="k", doi="10.1000/xyz", year=1999), settings=Settings()
    )
    assert outcome.status == "metadata-mismatch"
    assert [m.field for m in outcome.mismatches] == ["year"]


def test_verify_references_reports_summary_in_order(monkeypatch) -> None:
    papers = {"10.1000/xyz": _paper()}

    def fake_get(identifier, **kwargs):
        if identifier in papers:
            return papers[identifier]
        raise NotFoundError("openalex", "missing")

    def fake_search(query, **kwargs):
        return PipelineResult(papers=[], by_source={"openalex": 0})

    monkeypatch.setattr(pipeline, "get", fake_get)
    monkeypatch.setattr(pipeline, "search", fake_search)
    report = verify.verify_references(
        [
            verify.reference_from_identifier("10.1000/xyz"),
            verify.reference_from_identifier("10.1000/missing"),
        ],
        settings=Settings(),
    )
    assert [o.status for o in report.results] == ["verified", "not-found"]
    assert report.summary["verified"] == 1
    assert report.summary["not-found"] == 1
    payload = report.to_dict()
    assert payload["total"] == 2


# -- CLI --------------------------------------------------------------------


def test_cli_verify_json_and_fail_on(monkeypatch, tmp_path: Path, capsys) -> None:
    _setup_mock(monkeypatch, get=_paper())
    bib = tmp_path / "refs.bib"
    bib.write_text(bibtex_entry(_paper()), encoding="utf-8")

    code = main(["verify", "--from-file", str(bib), "--format", "json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["verified"] == 1

    code = main(
        ["verify", "--from-file", str(bib), "--fail-on", "unverified"]
    )
    assert code == 0
    capsys.readouterr()

    # A missing reference fails only when asked to.
    _setup_mock(
        monkeypatch,
        get=NotFoundError("openalex", "missing"),
        search=PipelineResult(papers=[], by_source={"openalex": 0}),
    )
    assert main(["verify", "10.1000/missing"]) == 0
    capsys.readouterr()
    assert main(["verify", "10.1000/missing", "--fail-on", "unverified"]) == 1
    capsys.readouterr()
    assert main(["verify"]) == 2


def test_mcp_report_verify_from_bib_and_identifiers(
    monkeypatch, tmp_path: Path
) -> None:
    paper = _paper()
    _setup_mock(monkeypatch, get=paper)
    bib = tmp_path / "refs.bib"
    bib.write_text(bibtex_entry(paper), encoding="utf-8")
    mcp_mod._set_settings(Settings())
    try:
        payload = mcp_mod._tool_report("verify", from_file=str(bib))
        assert payload["ok"] is True and payload["kind"] == "verify"
        assert payload["format"] == "json"
        assert payload["summary"]["verified"] == 1

        markdown = mcp_mod._tool_report(
            "verify", from_file=str(bib), format="markdown"
        )
        assert markdown["ok"] is True
        assert markdown["text"].startswith("| key | status | title | detail |")

        by_id = mcp_mod._tool_report("verify", identifiers=["10.1000/xyz"])
        assert by_id["ok"] is True
        assert by_id["summary"]["verified"] == 1
    finally:
        mcp_mod._set_settings(None)


def test_mcp_report_verify_rejects_bad_kind_arguments(tmp_path: Path) -> None:
    mcp_mod._set_settings(Settings())
    try:
        assert mcp_mod._tool_report("verify")["error"] == "ConfigurationError"
        for kwargs in (
            {"query": "x"},
            {"workspace": str(tmp_path)},
            {"format": "csv"},
            {"identifiers": ["10.1000/x"], "from_file": "refs.bib"},
        ):
            payload = mcp_mod._tool_report("verify", **kwargs)
            assert payload["ok"] is False, kwargs
            assert payload["error"] == "ConfigurationError", kwargs
    finally:
        mcp_mod._set_settings(None)
