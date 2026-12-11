"""Tests for safe JSON serialization (AR-031)."""

from __future__ import annotations

import pytest

from agentreplay.core.span import Span
from agentreplay.core.trace import Trace
from agentreplay.exceptions import StorageError
from agentreplay.storage.serialize import dumps_trace, loads_trace


def test_round_trip_with_span_and_datetime() -> None:
    trace = Trace.create("ser")
    span = Span.create("s", trace_id=trace.id, kind="llm")
    span.end()
    trace.add_span(span)
    trace.finalize()
    raw = dumps_trace(trace)
    assert "pickle" not in raw.lower()
    restored = loads_trace(raw)
    assert restored.id == trace.id
    assert restored.spans[0].name == "s"


def test_rejects_unsupported_types() -> None:
    from agentreplay.storage.serialize import _jsonable

    with pytest.raises(StorageError, match="Unsupported type"):
        _jsonable({1, 2, 3})
