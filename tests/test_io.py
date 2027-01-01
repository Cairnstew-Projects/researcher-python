"""Offline tests for bounded local input reads."""

from __future__ import annotations

import io

import pytest

from researcher_python import _io, export
from researcher_python.errors import ConfigurationError


def test_read_text_accepts_up_to_the_limit(tmp_path) -> None:
    path = tmp_path / "input.txt"
    path.write_text("1234567890", encoding="utf-8")
    assert _io.read_text(path, max_bytes=10) == "1234567890"


def test_read_text_rejects_an_oversized_file(tmp_path) -> None:
    path = tmp_path / "input.txt"
    path.write_text("1234567890", encoding="utf-8")
    with pytest.raises(OSError, match="maximum input size"):
        _io.read_text(path, max_bytes=9)


def test_read_text_rejects_an_invalid_limit(tmp_path) -> None:
    path = tmp_path / "input.txt"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="max_bytes"):
        _io.read_text(path, max_bytes=0)


def test_read_text_stream_rejects_an_oversized_stream() -> None:
    with pytest.raises(OSError, match="maximum input size"):
        _io.read_text_stream(io.StringIO("1234567890"), max_bytes=9)


def test_read_text_stream_counts_utf8_bytes() -> None:
    with pytest.raises(OSError, match="maximum input size"):
        _io.read_text_stream(io.StringIO("ééééé"), max_bytes=9)
    assert _io.read_text_stream(io.StringIO("éééé"), max_bytes=8) == "éééé"


def test_load_result_envelope_maps_the_size_limit_to_configuration_error(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_io, "DEFAULT_MAX_INPUT_BYTES", 10)
    path = tmp_path / "results.json"
    path.write_text('{"schema_version": 1, "papers": []}', encoding="utf-8")
    with pytest.raises(ConfigurationError, match="maximum input size"):
        export.load_result_envelope(path)
