"""Small Markdown rendering helpers shared by tables and reports."""

from __future__ import annotations

__all__ = ["md_cell"]


def md_cell(value: object) -> str:
    """Collapse whitespace and escape a value for a Markdown table cell."""
    if value is None:
        return ""
    text = " ".join(str(value).split())
    if not text:
        return ""
    return text.replace("\\", "\\\\").replace("|", "\\|")
