"""Unit tests for wrap_tool (AR-041)."""

from __future__ import annotations

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.instrumentation import wrap_tool
from agentreplay.replay.matching import compute_match_key


def test_wrap_tool_records_stable_match_key() -> None:
    calls = {"n": 0}

    def search(query: str) -> dict[str, str]:
        calls["n"] += 1
        return {"hit": query}

    tool = wrap_tool(search, name="search")
    recorder = Recorder()
    with recorder.trace("t") as trace:
        assert tool(query="alpha") == {"hit": "alpha"}
    assert calls["n"] == 1
    assert len(trace.interactions) == 1
    record = trace.interactions[0]
    expected = compute_match_key(
        kind="tool",
        name="search",
        request={"args": [], "kwargs": {"query": "alpha"}},
    )
    assert record.match_key == expected
    # Same inputs → same key
    assert (
        compute_match_key(
            kind="tool",
            name="search",
            request={"kwargs": {"query": "alpha"}, "args": []},
        )
        == expected
    )


def test_wrap_tool_records_failure_metadata() -> None:
    def fail() -> None:
        raise ValueError("nope")

    tool = wrap_tool(fail, name="fail")
    recorder = Recorder()
    with recorder.trace("t") as trace:
        with pytest.raises(ValueError, match="nope"):
            tool()
    assert trace.interactions
    assert trace.interactions[0].attributes.get("error.type") == "ValueError"
