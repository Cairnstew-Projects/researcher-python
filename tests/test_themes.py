"""Offline tests for the theme x source synthesis matrix."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import researcher_python.mcp_server as mcp_mod
import researcher_python.themes as themes_mod
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError, ExportError
from researcher_python.export import to_json
from researcher_python.models import Author, Paper
from researcher_python.themes import (
    Theme,
    derive_themes,
    load_themes_file,
    match_theme,
    parse_theme_flag,
    render_themed_csv,
    render_themed_markdown,
    themed_synthesis,
)


def _paper(doi: str, title: str, *, label: str = "core", **kwargs) -> Paper:
    defaults = dict(
        doi=doi,
        title=title,
        year=2020,
        authors=[Author(name=f"Author {doi}")],
        venue="Journal of AI",
        label=label,
    )
    defaults.update(kwargs)
    return Paper(**defaults)


def test_theme_parsing_and_files(tmp_path: Path) -> None:
    theme = parse_theme_flag("Governance = transparency, accountability , transparency")
    assert theme.name == "Governance"
    assert theme.terms == ("transparency", "accountability")
    with pytest.raises(ConfigurationError):
        parse_theme_flag("no equals")
    with pytest.raises(ConfigurationError):
        Theme(name="X", terms=())
    with pytest.raises(ConfigurationError):
        Theme(name=" ", terms=("x",))

    file = tmp_path / "themes.json"
    file.write_text(json.dumps({"themes": [{"name": "Safety", "terms": ["risk"]}]}))
    assert load_themes_file(file)[0].name == "Safety"
    file.write_text(json.dumps({"Governance": ["transparency"]}))
    assert load_themes_file(file)[0].terms == ("transparency",)
    file.write_text(json.dumps({"Governance": "transparency"}))
    assert load_themes_file(file)[0].terms == ("transparency",)
    file.write_text(json.dumps({"Governance": 7}))
    with pytest.raises(ConfigurationError, match="terms"):
        load_themes_file(file)
    file.write_text("{not json")
    with pytest.raises(ConfigurationError):
        load_themes_file(file)


def test_derive_themes_from_shared_keywords_deterministically() -> None:
    papers = [
        _paper("10.1/a", "A", keywords=["Governance", "Safety"]),
        _paper("10.1/b", "B", keywords=["governance", "Safety", "safety"]),
        _paper("10.1/c", "C", keywords=["governance", "Privacy"]),
    ]
    derived = derive_themes(papers, min_papers=2)
    assert [t.name for t in derived] == ["Governance", "Safety"]
    assert derive_themes(list(reversed(papers)), min_papers=2) == derived
    assert derive_themes(papers, min_papers=3) == (Theme("Governance", ("Governance",)),)
    with pytest.raises(ConfigurationError):
        derive_themes(papers, top=0)


def test_match_theme_prefers_notes_and_truncates() -> None:
    theme = Theme("Safety", ("risk",))
    paper = _paper(
        "10.1/a",
        "Risk in AI",
        abstract="A long abstract about risk " * 20,
        notes="Reader note mentioning risk management",
    )
    cell = match_theme(paper, theme)
    assert "Reader note mentioning risk" in cell
    assert len(cell) <= 180
    assert match_theme(paper, Theme("Unrelated", ("quantum",))) == ""
    fallback = _paper("10.1/b", "Title with risk", abstract="abstract")
    assert match_theme(fallback, theme) == "Title with risk"


def test_themed_synthesis_matrix_rows_and_columns() -> None:
    papers = [
        _paper(
            "10.1/a",
            "Governance transparency and safety",
            keywords=["transparency", "safety"],
            notes="notes about accountability",
        ),
        _paper(
            "10.1/b",
            "Accountability in AI",
            abstract="transparency matters; safety risk",
            keywords=["safety"],
        ),
        _paper("10.1/c", "Excluded", label="excluded", keywords=["safety"]),
    ]
    explicit = [
        Theme("Transparency", ("transparency",)),
        Theme("Safety", ("safety", "risk")),
    ]
    result = themed_synthesis(papers, explicit)
    assert result.labels == ("core", "general")
    assert len(result.columns) == 2
    keys = [c["cite_key"] for c in result.columns]
    assert len(set(keys)) == 2
    assert [row["theme"] for row in result.rows] == ["Transparency", "Safety"]
    for row in result.rows:
        assert row["synthesis"] == ""
        assert set(keys) <= set(row)
    safety_row = result.rows[1]
    assert all(safety_row[key] for key in keys)
    # Excluded paper is not a column.
    assert "Excluded" not in [c["title"] for c in result.columns]

    csv_text = render_themed_csv(result)
    assert csv_text.splitlines()[0] == f"theme,{','.join(keys)},synthesis"
    md_text = render_themed_markdown(result)
    assert md_text.splitlines()[0].startswith("| theme |")
    assert "| synthesis |" in md_text.splitlines()[0]


def test_themed_synthesis_escapes_cells_and_warns_without_keywords() -> None:
    paper = _paper("10.1/a", 'Title with | pipe and "quote"', notes="risk, danger | x\nnewline")
    result = themed_synthesis([paper], [Theme("Risk", ("risk",))])
    csv_text = render_themed_csv(result)
    assert '"risk, danger | x newline"' in csv_text

    formula_paper = _paper("10.1/f", "Formula", notes="=HYPERLINK(\"http://x\")")
    formula_result = themed_synthesis(
        [formula_paper], [Theme("Link", ("HYPERLINK",))]
    )
    assert "'=HYPERLINK(\"\"http://x\"\")" in render_themed_csv(formula_result)
    md_text = render_themed_markdown(result)
    assert "\\|" in md_text
    assert "synthesis" in md_text

    no_keywords = themed_synthesis([_paper("10.1/b", "No keywords")], None)
    assert no_keywords.themes == ()
    assert no_keywords.warnings and "no shared keywords" in no_keywords.warnings[0]


def test_themed_synthesis_label_and_screening_rules() -> None:
    papers = [
        _paper("10.1/a", "Core", label="core"),
        _paper("10.1/b", "General", label="general"),
    ]
    default = themed_synthesis(papers, [Theme("T", ("Core",))])
    assert len(default.columns) == 2
    only_core = themed_synthesis(papers, [Theme("T", ("Core",))], labels=("core",))
    assert len(only_core.columns) == 1
    with pytest.raises(ConfigurationError):
        themed_synthesis([_paper("10.1/c", "Excluded", label="excluded")], [Theme("T", ("x",))])
    unreviewed = [
        _paper("10.1/a", "Core", label="core"),
        _paper("10.1/b", "Unreviewed", label="unreviewed"),
    ]
    with pytest.raises(ExportError):
        themed_synthesis(
            unreviewed, [Theme("T", ("Core",))], require_screening=True
        )


def test_cli_synthesis_style_themes_and_report_parity(tmp_path, capsys) -> None:
    results = tmp_path / "results.json"
    papers = [
        _paper("10.1/a", "Transparency governance", label="core", keywords=["transparency"]),
        _paper("10.1/b", "Safety governance", label="general", keywords=["transparency"]),
    ]
    to_json(papers, results)
    code = main(
        [
            "synthesis",
            "--from-file",
            str(results),
            "--style",
            "themes",
            "--theme",
            "Transparency=transparency",
            "--format",
            "markdown",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "| theme |" in out and "| synthesis |" in out
    assert "Transparency" in out

    # Default cross-tab is unchanged.
    code = main(["synthesis", "--from-file", str(results), "--format", "csv"])
    assert code == 0
    legacy = capsys.readouterr().out
    assert legacy.startswith("year,")

    mcp_mod._set_settings(Settings(max_results=10, retries=0))
    try:
        payload = mcp_mod._tool_report(
            "synthesis",
            from_file=str(results),
            style="themes",
            themes=["Transparency=transparency"],
        )
        assert payload["ok"] is True and payload["style"] == "themes"
        assert len(payload["columns"]) == 2
        assert payload["themes"][0]["name"] == "Transparency"
        bad = mcp_mod._tool_report(
            "synthesis", from_file=str(results), style="nope"
        )
        assert bad["ok"] is False
        bad_kind = mcp_mod._tool_report(
            "matrix", from_file=str(results), style="themes"
        )
        assert bad_kind["ok"] is False
    finally:
        mcp_mod._set_settings(None)
