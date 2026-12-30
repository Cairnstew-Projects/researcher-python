"""Markdown/JSONL search-log rendering and legacy log parsing.

Kept apart from :mod:`researcher_python.workspace` so the log format and the
workspace store each own one concept.  The header and every row are rendered
from the same column tuple, so their cell counts cannot drift apart.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from ._coerce import as_int as _as_int
from ._markdown import md_cell
from .errors import WorkspaceError

__all__ = [
    "SearchLog",
    "append_jsonl",
    "append_markdown",
    "parse_legacy_log",
    "render_log_markdown",
]


def _text(value: Any) -> str:
    return " ".join(str(value).split())


#: Markdown log columns.  Header and rows are rendered from this one tuple, so
#: a header/row cell-count mismatch is structurally impossible.
_LOG_COLUMNS: tuple[tuple[str, Any], ...] = (
    ("when", lambda e: _text(e.get("at", ""))),
    ("query", lambda e: _text((e.get("params") or {}).get("query", ""))),
    ("field", lambda e: _text((e.get("params") or {}).get("field", "any"))),
    (
        "sources",
        lambda e: ", ".join(
            _text(s) for s in ((e.get("params") or {}).get("sources") or [])
        ),
    ),
    ("round", lambda e: str(e.get("round", ""))),
    ("kept", lambda e: str((e.get("outcome") or {}).get("kept", 0))),
    ("new", lambda e: str((e.get("outcome") or {}).get("new", ""))),
    ("seen", lambda e: str((e.get("outcome") or {}).get("seen", ""))),
    ("screened", lambda e: str((e.get("outcome") or {}).get("screened", ""))),
    ("dropped", lambda e: str((e.get("outcome") or {}).get("dropped", 0))),
    (
        "errors",
        lambda e: "; ".join(
            f"{name}: {(info or {}).get('type', 'error')}"
            for name, info in (e.get("errors") or {}).items()
        ),
    ),
    (
        "terms",
        lambda e: "; ".join(
            _text(t) for t in ((e.get("outcome") or {}).get("terms") or [])
        ),
    ),
)


def _row(entry: Mapping[str, Any]) -> str:
    return "| " + " | ".join(md_cell(getter(entry)) for _, getter in _LOG_COLUMNS) + " |"


def render_log_markdown(entries: Iterable[Mapping[str, Any]]) -> str:
    """Render the whole Markdown table from log entries.

    The header and every row are built by the same column tuple, which is why
    the historical 7-column-header / 6-cell-row bug cannot recur.
    """
    items = list(entries)
    header = "| " + " | ".join(name for name, _ in _LOG_COLUMNS) + " |"
    rule = "| " + " | ".join("---" for _ in _LOG_COLUMNS) + " |"
    rows = [_row(entry) for entry in items]
    return "\n".join([header, rule, *rows]) + "\n"


def append_jsonl(path: str | os.PathLike[str], entry: Mapping[str, Any]) -> None:
    """Append one JSON object as a line (the durable provenance record)."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(entry, ensure_ascii=False, sort_keys=False) + "\n"
    try:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(line)
    except OSError as exc:
        raise WorkspaceError(
            f"could not append to {target}: {exc}", cause=exc
        ) from exc


def append_markdown(path: str | os.PathLike[str], entry: Mapping[str, Any]) -> None:
    """Append one rendered row, writing the header only for an empty file.

    Used by the legacy ``--search-log FILE`` path, which has no JSONL backing
    store.  The row renderer is the same one a workspace uses.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        new_file = not target.exists() or target.stat().st_size == 0
        with open(target, "a", encoding="utf-8") as handle:
            if new_file:
                handle.write(render_log_markdown([]))
            handle.write(_row(entry) + "\n")
    except OSError as exc:
        raise WorkspaceError(
            f"could not append to {target}: {exc}", cause=exc
        ) from exc


class SearchLog:
    """A standalone log file, for callers that do not have a full workspace.

    ``jsonl=True`` writes the machine log; ``markdown=True`` writes the human
    table.  A workspace uses the module functions directly because it also
    needs to regenerate the Markdown from the JSONL; a bare ``--search-log``
    uses this class and writes Markdown only.
    """

    def __init__(
        self,
        path: str | os.PathLike[str],
        *,
        jsonl: bool = False,
        markdown: bool = True,
    ) -> None:
        self.path = Path(path)
        self.jsonl = jsonl
        self.markdown = markdown

    def append(self, entry: Mapping[str, Any]) -> None:
        if self.jsonl:
            append_jsonl(self.path, entry)
        if self.markdown:
            append_markdown(self.path, entry)


def _split_markdown_row(line: str) -> list[str]:
    """Split a Markdown table row on unescaped pipes."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    return [
        cell.strip().replace("\\|", "|")
        for cell in re.split(r"(?<!\\)\|", text)
    ]


def parse_legacy_log(text: str) -> list[dict[str, Any]]:
    """Parse a pre-workspace Markdown round log, tolerating its old shape.

    The historical writer emitted a 7-column header but 6-cell rows, with the
    field folded into the query cell as ``... `field=title` ``.  This parser
    accepts either shape and produces normal log entries with ``legacy: true``
    so imported provenance is distinguishable from workspace-written rows.
    """
    entries: list[dict[str, Any]] = []
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = _split_markdown_row(line)
        if not cells:
            continue
        if cells[0].lower() == "when":
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells):
            continue
        if len(cells) < 4:
            continue

        when = cells[0]
        field = "any"
        if len(cells) >= 6 and "`field=" in cells[1]:
            match = re.search(r"`field=([^`]+)`", cells[1])
            field = match.group(1) if match else "any"
            query = cells[1][: match.start()].strip() if match else cells[1]
            sources = cells[2]
            kept, dropped = cells[3], cells[4]
            terms = cells[5]
        elif len(cells) >= 7:
            query, field, sources = cells[1], cells[2] or "any", cells[3]
            kept, dropped, terms = cells[4], cells[5], cells[6]
        else:
            query = cells[1]
            sources = cells[2]
            kept, dropped = cells[3], cells[4]
            terms = cells[5] if len(cells) > 5 else ""

        entries.append(
            {
                "search_id": f"legacy-{len(entries) + 1}",
                "at": when,
                "round": 1,
                "channel": "legacy",
                "legacy": True,
                "package_version": "",
                "params": {
                    "query": query,
                    "sources": [
                        s.strip() for s in sources.split(",") if s.strip()
                    ],
                    "max_results": None,
                    "sort": "relevance",
                    "field": field,
                    "year_from": None,
                    "year_to": None,
                    "min_score": None,
                    "top_ratio": None,
                    "min_citations": None,
                    "round": 1,
                    "channel": "legacy",
                },
                "outcome": {
                    "returned": _as_int(kept) or 0,
                    "kept": _as_int(kept) or 0,
                    "new": None,
                    "seen": None,
                    "screened": None,
                    "total": None,
                    "dropped": _as_int(dropped) or 0,
                    "terms": [t.strip() for t in terms.split(";") if t.strip()],
                },
                "by_source": {},
                "errors": {},
                "duration_ms": 0,
            }
        )
    return entries
