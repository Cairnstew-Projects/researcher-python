"""Lenient JSON-value coercion shared by the model and workspace loaders."""

from __future__ import annotations

import math
import re
from typing import Any

__all__ = ["as_float", "as_int"]

_INT_RE = re.compile(r"-?\d+")
_FLOAT_RE = re.compile(r"-?\d+(?:\.\d+)?")


def as_float(value: Any) -> float | None:
    """Coerce to a finite ``float``; ``None`` for anything unparseable."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            number = float(value)
        except OverflowError:
            return None
        return number if math.isfinite(number) else None
    if isinstance(value, str):
        match = _FLOAT_RE.search(value)
        if match:
            number = float(match.group())
            return number if math.isfinite(number) else None
    return None


def as_int(value: Any) -> int | None:
    """Coerce to ``int``; ``None`` for anything unparseable."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        match = _INT_RE.search(value)
        if match:
            try:
                return int(match.group())
            except ValueError:
                return None
    return None
