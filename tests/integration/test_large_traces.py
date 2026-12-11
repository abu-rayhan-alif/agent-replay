"""Large-trace reliability tests (AR-141). Sized for CI runtime."""

from __future__ import annotations

from pathlib import Path

from agentreplay.core.recorder import Recorder
from agentreplay.debugging import diff_traces, summarize_trace
from agentreplay.evaluation import TraceSucceeded, run_evaluators
from agentreplay.replay import ReplaySession
from agentreplay.storage.serialize import dumps_trace, loads_trace
from agentreplay.storage.sqlite import SQLiteStorage
from agentreplay.testing import assert_status_ok

# Tuned for CI: large enough to stress catalogs/serialization, small enough to stay fast.
_SPANS = 250
_INTERACTIONS = 250


def _large_trace(*, name: str = "large"):
    recorder = Recorder()
    with recorder.trace(name, attributes={"size": "ci-large"}) as trace:
        for index in range(_SPANS):
            with recorder.span(
                f"step-{index}",
                attributes={"idx": index, "blob": "x" * 64},
            ):
                if index < _INTERACTIONS:
                    recorder.record_interaction(
                        f"op-{index % 25}",
                        kind="tool",
                        request={
                            "args": [],
                            "kwargs": {"i": index, "note": f"payload-{index}"},
                        },
                        response={"ok": True, "i": index},
                        attributes={"batch": index // 50},
                    )
    return trace


def test_large_trace_sqlite_round_trip(tmp_path: Path) -> None:
    trace = _large_trace()
    assert len(trace.spans) == _SPANS
    assert len(trace.interactions) == _INTERACTIONS
    assert_status_ok(trace)

    storage = SQLiteStorage(tmp_path / "large.db")
    storage.save_trace(trace)
    loaded = storage.load_trace(trace.id)
    assert loaded.schema_version == trace.schema_version
    assert len(loaded.spans) == _SPANS
    assert len(loaded.interactions) == _INTERACTIONS
    assert summarize_trace(loaded).span_count == _SPANS

    report = diff_traces(trace, loaded)
    assert report.identical

    text = dumps_trace(loaded)
    again = loads_trace(text)
    assert len(again.interactions) == _INTERACTIONS


def test_large_interaction_catalog_replay(tmp_path: Path) -> None:
    trace = _large_trace(name="large-replay")
    SQLiteStorage(tmp_path / "replay.db").save_trace(trace)
    with ReplaySession.from_trace(trace) as session:
        # Exhaust a subset of keys via resolve to ensure catalog scales.
        for record in list(trace.interactions)[:20]:
            session.resolve(record.match_key)
    assert session.result is not None
    assert session.result.matched >= 20

    evaluation = run_evaluators(trace, [TraceSucceeded()])
    assert evaluation.passed
