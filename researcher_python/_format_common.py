"""Small pure helpers shared by the scholarly and web bibliography writers.

The two formatters intentionally render different record models, but their
text folding, BibTeX escaping, key-collision suffixing and atomic export
wrapper are identical; keeping one copy prevents the two outputs from drifting.
"""

from __future__ import annotations

import os
import unicodedata
from typing import Any, TextIO

from ._io import atomic_text, label
from .errors import ExportError

__all__ = [
    "brace_safe",
    "family_name",
    "fold_ascii",
    "squash",
    "unique_key",
    "write_export",
]


def squash(value: Any) -> str:
    """Collapse whitespace and coerce to ``str`` (``""`` for ``None``)."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def fold_ascii(value: Any) -> str:
    """ASCII-fold ``value`` (a BibTeX key may not carry accents)."""
    text = squash(value)
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def brace_safe(value: Any) -> str:
    """A field value with braces removed, so it cannot unbalance an entry."""
    return squash(value).replace("{", "").replace("}", "")


def family_name(name: str) -> str:
    """Best-effort family name from a display name (``"Family, Given"`` kept)."""
    text = squash(name)
    if not text:
        return ""
    if "," in text:
        return text.split(",", 1)[0].strip()
    parts = text.split()
    return parts[-1] if parts else ""


def unique_key(base: str, used: set[str]) -> str:
    """``base``, then ``basea``/``baseb``/... so a document never repeats a key."""
    if base not in used:
        used.add(base)
        return base
    for index in range(26):
        candidate = f"{base}{chr(ord('a') + index)}"
        if candidate not in used:
            used.add(candidate)
            return candidate
    counter = 1
    while f"{base}{counter}" in used:
        counter += 1
    chosen = f"{base}{counter}"
    used.add(chosen)
    return chosen


def write_export(text: str, dest: str | os.PathLike[str] | TextIO) -> None:
    """Write rendered bibliography/matrix text to a path or open stream."""
    try:
        with atomic_text(dest) as handle:
            handle.write(text)
    except OSError as exc:
        raise ExportError(f"could not write {label(dest)}: {exc}", cause=exc) from exc
