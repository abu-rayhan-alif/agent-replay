"""Tests for Recorder (AR-021, AR-022)."""

from __future__ import annotations

import pytest

from agentreplay.core.context import get_current_span, get_current_trace, reset_context
from agentreplay.core.recorder import Recorder
from agentreplay.core.types import Status
from agentreplay.exceptions import AgentReplayError


def setup_function() -> None:
    reset_context()


def teardown_function() -> None:
    reset_context()


def test_nested_spans_and_finalize() -> None:
    recorder = Recorder()
    with recorder.trace("run") as trace:
        with recorder.span("root", kind="chain"):
            with recorder.span("tool", kind="tool") as span:
                recorder.record_interaction(
                    "search",
                    request={"q": "x"},
                    response={"hits": 1},
                )
                assert get_current_span() is span
                assert get_current_trace() is trace
    assert trace.finalized is True
    assert trace.status is Status.OK
    assert len(trace.spans) == 2
    assert len(trace.interactions) == 1
    assert trace.to_dict()["interactions"][0]["name"] == "search"


def test_exception_marks_error() -> None:
    recorder = Recorder()
    held: dict[str, object] = {}
    with pytest.raises(RuntimeError, match="boom"):
        with recorder.trace("fail") as trace:
            held["trace"] = trace
            with recorder.span("step"):
                raise RuntimeError("boom")
    finished = held["trace"]
    assert finished.finalized is True
    assert finished.status is Status.ERROR


def test_interaction_requires_span() -> None:
    recorder = Recorder()
    recorder.start_trace("t")
    with pytest.raises(AgentReplayError, match="active span"):
        recorder.record_interaction("x", request={})
    recorder.end_trace()
