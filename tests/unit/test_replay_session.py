"""Unit tests for ReplaySession (AR-060, AR-065)."""

from __future__ import annotations

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import ReplayError
from agentreplay.replay import ReplayResult, ReplaySession


def test_session_resolve_and_result() -> None:
    recorder = Recorder()
    with recorder.trace("rec") as trace:
        with recorder.span("s"):
            recorder.record_interaction(
                "search",
                kind="tool",
                request={"args": [], "kwargs": {"q": "a"}},
                response={"ok": True},
            )
    with ReplaySession.from_trace(trace) as session:
        record = session.resolve(trace.interactions[0].match_key)
        assert record.response == {"ok": True}
    result = session.result
    assert result is not None
    assert result.success
    assert result.matched == 1
    assert result.missing == 0
    payload = result.to_dict()
    assert "matched_keys" in payload
    assert all("ok" not in key for key in payload["matched_keys"])


def test_missing_match_key_raises() -> None:
    recorder = Recorder()
    with recorder.trace("empty") as trace:
        with recorder.span("s"):
            pass
    with ReplaySession.from_trace(trace) as session:
        with pytest.raises(ReplayError, match="No recorded interaction"):
            session.resolve("missing:key")
    assert session.result is not None
    assert not session.result.success
    assert session.result.missing == 1


def test_replay_result_round_trip() -> None:
    original = ReplayResult(
        success=True,
        matched=2,
        missing=0,
        extra=1,
        errors=[],
        matched_keys=["a", "b"],
        unused_keys=["c"],
        duration_ms=1.5,
        trace_id="t1",
    )
    assert ReplayResult.from_dict(original.to_dict()).matched == 2


def test_resolve_call_matches_recorded_interaction() -> None:
    recorder = Recorder()
    with recorder.trace("t2") as trace:
        with recorder.span("s"):
            recorder.record_interaction(
                "echo",
                kind="tool",
                request={"args": ["hi"], "kwargs": {}},
                response="hi",
            )
    with ReplaySession.from_trace(trace) as session:
        resolved = session.resolve_call(
            kind="tool",
            name="echo",
            request={"args": ["hi"], "kwargs": {}},
        )
        assert resolved.response == "hi"
