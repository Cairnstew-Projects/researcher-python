"""UTC timestamps for persisted artifacts (ISO-8601 with a trailing ``Z``)."""

from __future__ import annotations

from datetime import datetime, timezone

__all__ = ["now_utc"]


def now_utc() -> str:
    """Current UTC time as ISO-8601 seconds, e.g. ``2026-01-02T03:04:05.123456Z``."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
