"""Offline tests for the round delta / saturation report."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import researcher_python.mcp_server as mcp_mod
from researcher_python.cli import main
from researcher_python.config import Settings
from researcher_python.errors import ConfigurationError
from researcher_python.models import Paper
from researcher_python.pipeline import PipelineResult
from researcher_python.saturation import (
    render_saturation_markdown,
    round_summaries,
    saturation_report,
)
from researcher_python.workspace import SearchParams, Workspace


def _entry(
    round_number: int,
    query: str,
    *,
    returned: int,
    new: int,
    total: int,
    by_source: dict[str, int] | None = None,
    errors: dict[str, object] | None = None,
) -> dict:
    return {
        "round": round_number,
        "channel": "cli",
        "params": {"query": query, "round": round_number},
        "outcome": {
            "returned": returned,
            "kept": returned,
            "new": new,
            "seen": total - new,
            "total": total,
            "screened": 0,
        },
        "by_source": by_source if by_source is not None else {"openalex": returned},
        "errors": errors or {},
    }


def _paper(doi: str, title: str = "Paper") -> Paper:
    return Paper(doi=doi, title=title, sources=["openalex"])


def test_empty_workspace_is_no_data_with_warning() -> None:
    report = saturation_report([])
    assert report.rounds == ()
    assert report.verdict == "no_data"
    assert report.warnings
    assert "no search log rows" in report.warnings[0]


def test_round_summaries_fall_back_to_log_fields() -> None:
    entries = [
        _entry(1, "q1", returned=2, new=2, total=2),
        _entry(
            2,
            "q2",
            returned=3,
            new=1,
            total=3,
            errors={"crossref": {"type": "SourceError", "message": "boom"}},
        ),
    ]
    summaries = round_summaries(entries)
    assert [s.round for s in summaries] == [1, 2]
    first, second = summaries
    assert first.source == "log"
    assert (first.searches, first.identified, first.unique, first.new) == (1, 2, 2, 2)
    assert first.new_ratio == 1.0
    assert first.overlap_previous is None
    assert second.identified == 3 and second.unique == 3 and second.new == 1
    assert second.new_ratio == round(1 / 3, 4)
    assert second.errors == ("crossref",)
    assert second.queries[0]["query"] == "q2"


def test_verdict_thresholds() -> None:
    entries = [_entry(1, "q1", returned=100, new=100, total=100)]
    assert saturation_report(entries).verdict == "continuing"
    entries = [
        _entry(1, "q1", returned=100, new=100, total=100),
        _entry(2, "q2", returned=10, new=4, total=100),
    ]
    assert saturation_report(entries, new_ratio_threshold=0.03).verdict == "continuing"
    assert saturation_report(entries, new_ratio_threshold=0.05).verdict == "approaching"
    entries.append(_entry(3, "q3", returned=10, new=0, total=100))
    assert saturation_report(entries).verdict == "saturated"
    with pytest.raises(ConfigurationError):
        saturation_report(entries, new_ratio_threshold=0)


def test_snapshots_give_exact_new_overlap_and_new_terms() -> None:
    entries = [
        _entry(1, "q1", returned=2, new=2, total=2),
        _entry(2, "q2", returned=3, new=1, total=3),
    ]
    snapshots = {
        1: [_paper("10.1/a", "Alpha"), _paper("10.1/b", "Beta")],
        2: [
            _paper("10.1/a", "Alpha"),
            _paper("10.1/b", "Beta"),
            _paper("10.1/c", "Quantum widgets and novel phrasing"),
        ],
    }
    report = saturation_report(entries, snapshots)
    assert [s.source for s in report.rounds] == ["snapshot", "snapshot"]
    second = report.rounds[1]
    assert (second.unique, second.new, second.overlap_previous) == (3, 1, 2)
    assert second.new_ratio == round(1 / 3, 4)
    assert "quantum" in report.new_terms
    assert report.verdict == "continuing"
    assert "saturation signal: **continuing**" in render_saturation_markdown(report)


def test_missing_snapshot_is_warned_and_snapshot_only_round_works() -> None:
    report = saturation_report(
        [_entry(1, "q1", returned=2, new=2, total=2)],
        {2: [_paper("10.1/a"), _paper("10.1/b")]},
    )
    rounds = {r.round: r for r in report.rounds}
    assert rounds[1].source == "log"
    assert rounds[2].source == "snapshot"
    assert rounds[2].new == 2 and rounds[2].unique == 2
    assert any("round 1: no snapshot" in w for w in report.warnings)


def _workspace_with_two_rounds(tmp_path: Path) -> Workspace:
    ws = Workspace(tmp_path / "ws", settings=Settings())
    ws.record_search(
        SearchParams(query="one", sources=("openalex",), round=1),
        PipelineResult(papers=[_paper("10.1/a")], by_source={"openalex": 1}),
    )
    ws.start_round()
    ws.record_search(
        SearchParams(query="two", sources=("openalex",), round=2),
        PipelineResult(
            papers=[_paper("10.1/a"), _paper("10.1/b")],
            by_source={"openalex": 2},
        ),
    )
    ws.start_round()
    return ws


def test_workspace_round_report_is_read_only_and_cli_renders(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _workspace_with_two_rounds(tmp_path)
    before = {
        path.name: path.read_text()
        for path in sorted(ws.path.glob("*"))
        if path.is_file()
    }
    report = ws.round_report()
    assert [r.round for r in report.rounds] == [1, 2]
    assert report.rounds[-1].source == "snapshot"
    after = {
        path.name: path.read_text()
        for path in sorted(ws.path.glob("*"))
        if path.is_file()
    }
    assert before == after

    code = main(["workspace", "saturation", str(ws.path), "--format", "json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["verdict"] in ("continuing", "approaching", "saturated")
    assert payload["rounds"][0]["round"] == 1

    code = main(["workspace", "saturation", str(ws.path)])
    assert code == 0
    assert "saturation signal:" in capsys.readouterr().out

    missing = tmp_path / "not-a-workspace"
    assert main(["workspace", "saturation", str(missing)]) == 2


def test_mcp_report_saturation(tmp_path: Path) -> None:
    ws = _workspace_with_two_rounds(tmp_path)
    mcp_mod._set_settings(Settings(max_results=10, retries=0))
    mcp_mod._set_workspace(None)
    try:
        payload = mcp_mod._tool_report("saturation", workspace=str(ws.path))
        assert payload["ok"] is True and payload["kind"] == "saturation"
        assert payload["verdict"]
        md = mcp_mod._tool_report(
            "saturation", workspace=str(ws.path), format="markdown"
        )
        assert "saturation signal:" in md["text"]
        missing = mcp_mod._tool_report("saturation")
        assert missing["ok"] is False
        bad = mcp_mod._tool_report("saturation", workspace=str(ws.path), threshold=0)
        assert bad["ok"] is False
    finally:
        mcp_mod._set_workspace(None)
        mcp_mod._set_settings(None)
