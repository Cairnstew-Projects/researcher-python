"""Atomic file publication shared by export, workspace and handoff writers.

A sibling temp file is written and flushed, then :func:`os.replace` publishes
it only after the write succeeds, so an interrupted process never leaves a
half-written artifact behind.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TextIO

__all__ = ["atomic_text_file", "atomic_write_json", "atomic_write_text"]


@contextmanager
def atomic_text_file(path: Path) -> Iterator[TextIO]:
    """Yield a writable handle for ``path``'s sibling temp file, then replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # mkstemp gives a unique name even when two writers share a directory;
    # a PID suffix would not.
    fd, temp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=f"{path.name}.", suffix=".tmp"
    )
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            yield handle
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def atomic_write_text(path: str | os.PathLike[str], text: str) -> None:
    """Write UTF-8 ``text`` to ``path`` atomically."""
    with atomic_text_file(Path(path)) as handle:
        handle.write(text)


def atomic_write_json(
    path: str | os.PathLike[str], payload: Mapping[str, Any]
) -> None:
    """Write ``payload`` as pretty JSON with a trailing newline, atomically."""
    with atomic_text_file(Path(path)) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=False)
        handle.write("\n")
