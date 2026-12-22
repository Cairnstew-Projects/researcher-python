"""Redact credentials from user-visible transport error messages.

Adapters send API keys and contact addresses as query parameters or headers.
HTTP libraries often echo the full URL in connection/timeout exceptions, which
would otherwise reach CLI output, MCP error payloads and logs.  Callers pass
their configured secret values so exact matches are removed, and a small URL
pattern catches named credential parameters even when the value was encoded or
was not one of the explicitly supplied secrets.
"""

from __future__ import annotations

import re

__all__ = ["redact"]

_SECRET_QUERY = re.compile(
    r"(?i)([?&](?:api_key|key|mailto|email|access_token|token|client_secret)=)"
    r"[^&\s\"'<>]+"
)


def redact(text: object, *secrets: str) -> str:
    """Return ``text`` with configured secrets and URL credential values masked."""
    message = str(text or "")
    for secret in sorted((item for item in secrets if item), key=len, reverse=True):
        message = message.replace(secret, "[REDACTED]")
    return _SECRET_QUERY.sub(r"\1[REDACTED]", message)
