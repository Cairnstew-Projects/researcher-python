"""Bounded text reads for local files and streams supplied by callers.

Result sets, batch files and logs can be arbitrarily large; reading one
without a cap would allocate until the process fails.  The limit leaves room
for realistic corpora while turning an oversized input into an ordinary
``OSError`` that existing callers already map to their configuration/export
error.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TextIO

__all__ = [
    "DEFAULT_MAX_INPUT_BYTES",
    "read_text",
    "read_text_stream",
]

#: Hard ceiling on one caller-supplied text input (100 MiB).
DEFAULT_MAX_INPUT_BYTES = 100 * 1024 * 1024


def _checked_limit(limit: int | None) -> int:
    value = DEFAULT_MAX_INPUT_BYTES if limit is None else limit
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"max_bytes must be a positive integer, got {value!r}")
    return value


def read_text(
    path: str | os.PathLike[str], *, max_bytes: int | None = None
) -> str:
    """Read UTF-8 text from ``path``, refusing inputs over ``max_bytes``."""
    limit = _checked_limit(max_bytes)
    target = Path(os.fspath(path))
    with open(target, "rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise OSError(
            f"{target} exceeds the maximum input size of {limit} bytes"
        )
    return data.decode("utf-8")


def read_text_stream(stream: TextIO, *, max_bytes: int | None = None) -> str:
    """Read text from an open text stream, refusing inputs over ``max_bytes``."""
    limit = _checked_limit(max_bytes)
    text = stream.read(limit + 1)
    if len(text) > limit:
        raise OSError(
            f"input stream exceeds the maximum input size of {limit} bytes"
        )
    return text
