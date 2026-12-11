"""Unit tests for regression assertion helpers (AR-091)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.testing import (
    assert_interactions_match_fixture,
    assert_no_error_spans,
    assert_span_present,
    assert_status_ok,
    assert_traces_equivalent,
    load_trace_fixture,
)


def test_assert_helpers_pass_and_fail() -> None:
    root = Path(__file__).resolve().parents[1] / "fixtures"
    baseline = load_trace_fixture("golden-basic", root=root)
    assert_status_ok(baseline)
    assert_span_present(baseline, "work")
    assert_no_error_spans(baseline)

    recorder = Recorder()
    with recorder.trace("bad") as bad:
        with recorder.span("other"):
            pass
    with pytest.raises(AssertionError, match="span named"):
        assert_span_present(bad, "work")

    recorder2 = Recorder()
    try:
        with recorder2.trace("err") as err:
            raise RuntimeError("x")
    except RuntimeError:
        pass
    with pytest.raises(AssertionError, match="status"):
        assert_status_ok(err)


def test_assert_interactions_and_equivalence() -> None:
    root = Path(__file__).resolve().parents[1] / "fixtures"
    baseline = load_trace_fixture("golden-basic", root=root)
    # Same logical interactions via from_dict clone
    clone = type(baseline).from_dict(baseline.to_dict())
    assert_interactions_match_fixture(clone, baseline)
    assert_traces_equivalent(clone, baseline)

    recorder = Recorder()
    with recorder.trace("divergent") as other:
        with recorder.span("work"):
            recorder.record_interaction(
                "echo",
                kind="tool",
                request={"args": [], "kwargs": {"text": "bye"}},
                response="bye",
            )
    with pytest.raises(AssertionError, match="do not match"):
        assert_interactions_match_fixture(other, baseline)
