"""Async context behavior (AR-024).

A single ``Recorder`` instance is not safe for overlapping concurrent traces.
Each asyncio task should use its own ``Recorder``. Contextvars remain task-local.
"""

from __future__ import annotations

import asyncio

import pytest

from agentreplay.core.context import get_current_trace, reset_context
from agentreplay.core.recorder import Recorder


@pytest.mark.asyncio  # type: ignore[misc]
async def test_contextvars_are_task_local_with_separate_recorders() -> None:
    reset_context()

    async def worker(name: str) -> str:
        recorder = Recorder()
        with recorder.trace(name):
            await asyncio.sleep(0)
            current = get_current_trace()
            assert current is not None
            return current.name

    first, second = await asyncio.gather(worker("a"), worker("b"))
    assert {first, second} == {"a", "b"}
    reset_context()
