"""Concurrency and context isolation (AR-142)."""

from __future__ import annotations

import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from agentreplay.core.context import get_current_trace, reset_context
from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import AgentReplayError
from agentreplay.replay import ReplaySession


def test_shared_recorder_rejects_overlapping_traces() -> None:
    recorder = Recorder()
    with recorder.trace("outer"):
        with pytest.raises(AgentReplayError, match="already active"):
            recorder.start_trace("inner")


@pytest.mark.asyncio  # type: ignore[misc]
async def test_overlapping_async_tasks_need_separate_recorders() -> None:
    reset_context()
    shared = Recorder()

    async def bad_worker(name: str) -> None:
        with shared.trace(name):
            await asyncio.sleep(0.01)

    # Overlapping use of one Recorder across tasks is unsupported and must fail
    # clearly (or serialize incorrectly). We assert at least one failure path.
    results = await asyncio.gather(
        bad_worker("t1"), bad_worker("t2"), return_exceptions=True
    )
    assert any(isinstance(item, AgentReplayError) for item in results)
    reset_context()


@pytest.mark.asyncio  # type: ignore[misc]
async def test_async_tasks_isolated_with_per_task_recorders() -> None:
    reset_context()

    async def worker(name: str) -> str:
        recorder = Recorder()
        with recorder.trace(name) as trace:
            await asyncio.sleep(0)
            current = get_current_trace()
            assert current is not None
            assert current.id == trace.id
            return current.name

    names = await asyncio.gather(*(worker(f"task-{i}") for i in range(8)))
    assert set(names) == {f"task-{i}" for i in range(8)}
    reset_context()


def test_threads_isolated_with_per_thread_recorders() -> None:
    reset_context()
    seen: dict[str, str] = {}
    lock = threading.Lock()

    def worker(name: str) -> None:
        recorder = Recorder()
        with recorder.trace(name) as trace:
            current = get_current_trace()
            assert current is not None
            assert current.id == trace.id
            with lock:
                seen[name] = current.id

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(worker, [f"th-{i}" for i in range(8)]))
    assert len(seen) == 8
    assert len(set(seen.values())) == 8
    reset_context()


def test_replay_sessions_are_not_nested() -> None:
    recorder = Recorder()
    with recorder.trace("replay-base") as trace:
        with recorder.span("s"):
            recorder.record_interaction(
                "echo",
                kind="tool",
                request={"args": [], "kwargs": {"x": 1}},
                response={"x": 1},
            )
    with ReplaySession.from_trace(trace):
        with pytest.raises(Exception, match="already active"):
            with ReplaySession.from_trace(trace):
                pass
