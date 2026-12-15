"""Offline tests for the extraction note template."""

from __future__ import annotations

from pathlib import Path

import researcher_python.extract as extract_module
from researcher_python.cli import main
from researcher_python.export import to_json
from researcher_python.models import Author, Paper
from researcher_python.notes import EXTRACTION_SECTIONS, render_extraction_template


def _paper() -> Paper:
    return Paper(
        title="Agentic AI security",
        doi="10.1000/xyz",
        year=2024,
        venue="Journal of AI",
        authors=[Author(name="Ada Lovelace"), Author(name="Alan Turing")],
    )


def test_template_contains_every_section_prompt_and_metadata() -> None:
    text = render_extraction_template("paper.pdf", paper=_paper())
    for section, prompts in EXTRACTION_SECTIONS:
        assert f"## {section}" in text
        for prompt_id, prompt_text in prompts:
            assert prompt_id in text
            assert prompt_text in text
    assert "# Extraction notes — Agentic AI security" in text
    assert "- DOI: 10.1000/xyz" in text
    assert "- Authors: Ada Lovelace; Alan Turing" in text
    assert "- Source: paper.pdf" in render_extraction_template("paper.pdf")


def test_template_is_deterministic_and_appends_page_anchored_quotes() -> None:
    quotes = [
        {"page": 3, "term": "governance", "text": "AI governance matters."},
        {"page": 7, "term": "", "text": "A second passage."},
    ]
    first = render_extraction_template("paper.pdf", paper=_paper(), quotes=quotes)
    second = render_extraction_template("paper.pdf", paper=_paper(), quotes=quotes)
    assert first == second
    assert "## Extracted quotes (page-anchored)" in first
    assert '- p. 3 — "AI governance matters." _(term: governance)_' in first
    assert '- p. 7 — "A second passage."' in first
    assert "Extracted quotes" not in render_extraction_template("paper.pdf", quotes=[])


def test_cli_extract_template_writes_sidecar_and_refuses_overwrite(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF-1.7 fake")
    expected = tmp_path / "paper.notes.md"

    code = main(["extract", str(pdf), "--template"])
    assert code == 0
    assert expected.is_file()
    assert "A3a" in expected.read_text()
    assert "wrote" in capsys.readouterr().err

    code = main(["extract", str(pdf), "--template"])
    assert code == 1  # refuses to overwrite; reported per file
    assert "already exists" in capsys.readouterr().err

    code = main(["extract", str(pdf), "--template", "--force"])
    assert code == 0
    capsys.readouterr()


def test_cli_extract_template_uses_result_file_metadata_and_quotes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch
) -> None:
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF-1.7 fake")
    results = tmp_path / "results.json"
    to_json([_paper(), Paper(title="Other", doi="10.1/other")], results)
    out = tmp_path / "custom.md"
    monkeypatch.setattr(
        extract_module,
        "find_quotes",
        lambda path, **kwargs: [
            {"page": 2, "term": "governance", "text": "Quoted passage."}
        ],
    )
    code = main(
        [
            "extract",
            str(pdf),
            "--template",
            "--from-file",
            str(results),
            "--id",
            "10.1000/xyz",
            "--quotes",
            "--terms",
            "governance",
            "--out",
            str(out),
        ]
    )
    assert code == 0
    text = out.read_text()
    assert "Agentic AI security" in text
    assert 'p. 2 — "Quoted passage."' in text
    capsys.readouterr()


def test_cli_extract_template_errors(tmp_path: Path, capsys) -> None:
    pdf_a = tmp_path / "a.pdf"
    pdf_b = tmp_path / "b.pdf"
    pdf_a.write_bytes(b"%PDF")
    pdf_b.write_bytes(b"%PDF")
    assert main(["extract", str(pdf_a), str(pdf_b), "--template", "--out", str(tmp_path / "x.md")]) == 2
    capsys.readouterr()
    results = tmp_path / "results.json"
    to_json([_paper()], results)
    assert main(["extract", str(pdf_a), "--template", "--from-file", str(results), "--id", "missing"]) == 2
    capsys.readouterr()
