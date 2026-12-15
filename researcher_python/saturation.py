"""Round deltas and a saturation signal for a workspace.

The multi-round loop says to keep refining keywords until a round stops
surfacing materially new sources, terms or understanding (``research-methods``
§2, §10 round 4).  This module turns the workspace's append-only search log
and round snapshots into a read-only report: what each round added, how it
overlapped the previous round, its per-query yield, and a heuristic signal.

It is deliberately pure: pass the log entries and optional snapshots (round ->
papers or ids), and the same report can be rendered for CLI, MCP or a methods
appendix.  Missing snapshots are reported as warnings; numbers are never
invented.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .errors import ConfigurationError
from .models import Paper
from .vocabulary import mine_vocabulary

__all__ = [
    "DEFAULT_NEW_RATIO_THRESHOLD",
    "SaturationReport",
    "RoundSummary",
    "render_saturation_markdown",
    "round_summaries",
    "saturation_report",
]

DEFAULT_NEW_RATIO_THRESHOLD = 0.05


def _as_int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _entry_identified(entry: Mapping[str, Any]) -> int:
    by_source = entry.get("by_source") or {}
    if isinstance(by_source, Mapping) and by_source:
        return sum(_as_int(v) for v in by_source.values())
    outcome = entry.get("outcome") or {}
    if isinstance(outcome, Mapping):
        return _as_int(outcome.get("returned", outcome.get("kept", 0)))
    return 0


def _paper_key(paper: Paper) -> str:
    return paper.primary_id() or paper.title


def _keys_from_snapshot(
    items: Iterable[Paper | str],
) -> tuple[set[str], list[Paper]]:
    keys: set[str] = set()
    papers: list[Paper] = []
    for item in items:
        if isinstance(item, Paper):
            keys.add(_paper_key(item))
            papers.append(item)
        else:
            keys.add(str(item))
    return keys, papers


@dataclass(frozen=True, slots=True)
class RoundSummary:
    round: int
    searches: int
    identified: int
    unique: int | None
    new: int
    new_ratio: float | None
    overlap_previous: int | None
    queries: tuple[dict[str, Any], ...]
    errors: tuple[str, ...]
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "round": self.round,
            "searches": self.searches,
            "identified": self.identified,
            "unique": self.unique,
            "new": self.new,
            "new_ratio": self.new_ratio,
            "overlap_previous": self.overlap_previous,
            "queries": list(self.queries),
            "errors": list(self.errors),
            "source": self.source,
        }


@dataclass(frozen=True, slots=True)
class SaturationReport:
    rounds: tuple[RoundSummary, ...]
    verdict: str
    threshold: float
    warnings: tuple[str, ...]
    new_terms: tuple[str, ...]
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "rounds": [r.to_dict() for r in self.rounds],
            "verdict": self.verdict,
            "threshold": self.threshold,
            "warnings": list(self.warnings),
            "new_terms": list(self.new_terms),
            "note": self.note,
        }


def _query_entry(entry: Mapping[str, Any]) -> dict[str, Any]:
    params = entry.get("params") or {}
    outcome = entry.get("outcome") or {}
    return {
        "query": params.get("query", "") if isinstance(params, Mapping) else "",
        "channel": entry.get("channel") or "search",
        "round": _as_int(entry.get("round", 1)),
        "returned": _as_int(outcome.get("returned", outcome.get("kept", 0)))
        if isinstance(outcome, Mapping)
        else 0,
        "new": _as_int(outcome.get("new", 0)) if isinstance(outcome, Mapping) else 0,
        "by_source": dict(entry.get("by_source") or {})
        if isinstance(entry.get("by_source"), Mapping)
        else {},
    }


def round_summaries(
    entries: Iterable[Mapping[str, Any]],
    snapshots: Mapping[int, Sequence[Paper | str]] | None = None,
) -> list[RoundSummary]:
    """Group log rows (and optional snapshots) into per-round summaries."""
    snapshots = dict(snapshots or {})
    grouped: dict[int, list[Mapping[str, Any]]] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        number = _as_int(entry.get("round", 1)) or 1
        grouped.setdefault(number, []).append(entry)

    snapshot_keys: dict[int, set[str]] = {}
    for number, items in snapshots.items():
        keys, _ = _keys_from_snapshot(items)
        snapshot_keys[int(number)] = keys

    round_numbers = sorted(set(grouped) | set(snapshot_keys))
    previous_ids: set[str] | None = None
    summaries: list[RoundSummary] = []
    for number in round_numbers:
        rows = grouped.get(number, [])
        queries = tuple(_query_entry(row) for row in rows)
        errors = sorted(
            {
                str(name)
                for row in rows
                for name in (row.get("errors") or {})
                if isinstance(row.get("errors"), Mapping)
            }
        )
        identified = sum(_entry_identified(row) for row in rows)
        if number in snapshot_keys:
            ids = snapshot_keys[number]
            new = (
                len(ids - previous_ids)
                if previous_ids is not None
                else len(ids)
            )
            unique = len(ids)
            overlap = len(ids & previous_ids) if previous_ids is not None else None
            source = "snapshot"
            previous_ids = ids
        else:
            total = 0
            new_from_log = 0
            for row in rows:
                outcome = row.get("outcome") or {}
                if isinstance(outcome, Mapping):
                    total = max(total, _as_int(outcome.get("total", 0)))
                    new_from_log += _as_int(outcome.get("new", 0))
            unique = total if rows else None
            new = new_from_log
            overlap = None
            source = "log"
            previous_ids = None
        ratio = (
            round(new / unique, 4)
            if unique not in (None, 0)
            else None
        )
        summaries.append(
            RoundSummary(
                round=number,
                searches=len(rows),
                identified=identified,
                unique=unique,
                new=new,
                new_ratio=ratio,
                overlap_previous=overlap,
                queries=queries,
                errors=tuple(errors),
                source=source,
            )
        )
    return summaries


def saturation_report(
    entries: Iterable[Mapping[str, Any]],
    snapshots: Mapping[int, Sequence[Paper | str]] | None = None,
    *,
    new_ratio_threshold: float = DEFAULT_NEW_RATIO_THRESHOLD,
    vocabulary_top: int = 10,
) -> SaturationReport:
    """Build the round-delta report and a heuristic saturation verdict.

    The verdict is a **signal**, not a proof: ``saturated`` when the latest
    round added no records, ``approaching`` when its new-record ratio is at or
    below ``new_ratio_threshold``, else ``continuing``.  A workspace with no
    rounds is ``no_data``.
    """
    if not 0.0 < float(new_ratio_threshold) <= 1.0:
        raise ConfigurationError(
            f"new_ratio_threshold must be in (0.0, 1.0], got {new_ratio_threshold!r}"
        )
    entry_list = [e for e in entries if isinstance(e, Mapping)]
    snapshot_map = dict(snapshots or {})
    summaries = round_summaries(entry_list, snapshot_map)
    warnings: list[str] = []
    if not entry_list and not snapshot_map:
        warnings.append("no search log rows or round snapshots")
    for summary in summaries:
        if summary.source == "log" and summary.searches:
            warnings.append(
                f"round {summary.round}: no snapshot; new/unique derived from the "
                "log rows and overlap_previous is unavailable"
            )

    # Optional vocabulary delta between the last two snapshots when Paper
    # objects are available.
    new_terms: tuple[str, ...] = ()
    if len(snapshot_map) >= 2 and summaries:
        latest_number = summaries[-1].round
        latest_items = snapshot_map.get(latest_number)
        if latest_items and all(isinstance(p, Paper) for p in latest_items):
            earlier_keys: set[str] = set()
            for number, items in snapshot_map.items():
                if int(number) >= latest_number:
                    continue
                keys, _ = _keys_from_snapshot(items)
                earlier_keys |= keys
            latest_papers = [p for p in latest_items if isinstance(p, Paper)]
            new_papers = [
                p for p in latest_papers if _paper_key(p) not in earlier_keys
            ]
            if new_papers:
                query = ""
                if summaries[-1].queries:
                    query = str(summaries[-1].queries[-1].get("query") or "")
                report = mine_vocabulary(
                    new_papers, query, top=vocabulary_top
                )
                new_terms = tuple(t.term for t in report.novel[:vocabulary_top])

    if not summaries:
        verdict = "no_data"
    else:
        latest = summaries[-1]
        if latest.new == 0:
            verdict = "saturated"
        elif latest.new_ratio is not None and latest.new_ratio <= new_ratio_threshold:
            verdict = "approaching"
        else:
            verdict = "continuing"

    return SaturationReport(
        rounds=tuple(summaries),
        verdict=verdict,
        threshold=float(new_ratio_threshold),
        warnings=tuple(warnings),
        new_terms=new_terms,
        note=(
            "heuristic signal from new-record yield; confirm against reading, "
            "not as an instruction to stop"
        ),
    )


def render_saturation_markdown(report: SaturationReport) -> str:
    lines = [
        "| round | searches | identified | unique | new | new_ratio | overlap_previous | errors |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in report.rounds:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.round),
                    str(row.searches),
                    str(row.identified),
                    "" if row.unique is None else str(row.unique),
                    str(row.new),
                    "" if row.new_ratio is None else f"{row.new_ratio:.4f}",
                    "" if row.overlap_previous is None else str(row.overlap_previous),
                    ", ".join(row.errors) if row.errors else "-",
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append(f"saturation signal: **{report.verdict}** (threshold {report.threshold})")
    lines.append(f"_{report.note}_")
    if report.new_terms:
        lines.append("")
        lines.append("new terms (latest round): " + ", ".join(report.new_terms))
    if report.warnings:
        lines.append("")
        lines.append("warnings:")
        for warning in report.warnings:
            lines.append(f"- {warning}")
    return "\n".join(lines) + "\n"
