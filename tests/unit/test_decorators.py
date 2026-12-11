"""Unit tests for function instrumentation (AR-040)."""

from __future__ import annotations

import warnings

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.core.types import Status
from agentreplay.exceptions import InstrumentationError
from agentreplay.instrumentation import instrument


def test_instrument_records_nested_spans() -> None:
    recorder = Recorder()

    @instrument(name="inner", kind="custom")
    def inner(value: int) -> int:
        return value + 1

    @instrument(name="outer")
    def outer(value: int) -> int:
        return inner(value)

    with recorder.trace("run"):
        assert outer(1) == 2
    assert recorder.active_trace is None
    # Trace finalized via context manager
    # Re-open pattern: capture via recorder during with
    recorder2 = Recorder()
    with recorder2.trace("run2") as trace:
        assert outer(2) == 3
    assert len(trace.spans) >= 2
    assert all(span.finalized for span in trace.spans)


def test_instrument_marks_error_and_reraises() -> None:
    recorder = Recorder()

    @instrument(name="boom")
    def boom() -> None:
        raise RuntimeError("fail")

    with recorder.trace("err") as trace:
        with pytest.raises(RuntimeError, match="fail"):
            boom()
    assert trace.spans
    assert trace.spans[0].status == Status.ERROR


def test_instrument_warns_without_trace() -> None:
    @instrument(name="orphan", on_missing="warn")
    def orphan() -> str:
        return "ok"

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert orphan() == "ok"
    assert any(issubclass(item.category, UserWarning) for item in caught)


def test_instrument_raise_without_trace() -> None:
    @instrument(name="orphan", on_missing="raise")
    def orphan() -> str:
        return "ok"

    with pytest.raises(InstrumentationError):
        orphan()
