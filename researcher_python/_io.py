"""Internal filesystem helpers shared by exporters and stateful stores.

Atomic writes live in one place so every writer uses the same
temp-file-then-``os.replace`` behaviour instead of a near-copy per module.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TextIO

from .errors import ExportError

__all__ = ["atomic_text", "is_path", "label", "write_text_atomic"]


def is_path(value: Any) -> bool:
    """Whether ``value`` names a filesystem path rather than an open stream."""
    return isinstance(value, (str, os.PathLike))


def label(value: Any) -> str:
    """A readable name for a path or a stream, used in error messages."""
    return os.fspath(value) if is_path(value) else "<stream>"


@contextmanager
def atomic_text(dest: Any) -> Iterator[TextIO]:
    """Yield a writable handle; a path is written to a sibling temp file first."""
    if is_path(dest):
        path = Path(os.fspath(dest))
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
        return

    if not hasattr(dest, "write"):
        raise ExportError(
            f"dest must be a path or a text file object, got {type(dest).__name__}"
        )
    yield dest


def write_text_atomic(path: str | os.PathLike[str], text: str) -> None:
    """Write ``text`` to ``path`` via a sibling temp file, then ``os.replace``."""
    with atomic_text(path) as handle:
        handle.write(text)
