"""Unit tests for record_llm_call (AR-042)."""

from __future__ import annotations

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import InstrumentationError
from agentreplay.instrumentation import record_llm_call
from agentreplay.replay import ReplaySession


def test_record_llm_call_creates_span_and_interaction() -> None:
    recorder = Recorder()
    with recorder.trace("llm-run") as trace:
        result = record_llm_call(
            name="chat",
            model="fake-model",
            request={"messages": [{"role": "user", "content": "hi"}]},
            response={"content": "hello"},
            usage={"prompt_tokens": 3, "completion_tokens": 1},
        )
    assert result == {"content": "hello"}
    assert any(span.kind.value == "llm" for span in trace.spans)
    assert len(trace.interactions) == 1
    assert trace.interactions[0].attributes.get("llm.model") == "fake-model"


def test_record_llm_call_replays_offline() -> None:
    recorder = Recorder()
    with recorder.trace("rec") as trace:
        record_llm_call(
            name="chat",
            match_id="fixed",
            request={"prompt": "x"},
            response={"content": "cached"},
        )
    with ReplaySession.from_trace(trace):
        out = record_llm_call(
            name="chat",
            match_id="fixed",
            request={"prompt": "x"},
            response={"content": "should-not-use"},
        )
    assert out == {"content": "cached"}


def test_record_llm_requires_trace() -> None:
    with pytest.raises(InstrumentationError):
        record_llm_call(request={"a": 1}, response={"b": 2})
