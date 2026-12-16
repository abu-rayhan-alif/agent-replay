"""Tests for storage protocol + in-memory backend (AR-030)."""

from __future__ import annotations

import pytest

from agentreplay.core.trace import Trace
from agentreplay.exceptions import StorageError
from agentreplay.storage.base import ListFilter, StorageBackend
from agentreplay.storage.memory import InMemoryStorage


def _finalized(name: str = "t") -> Trace:
    trace = Trace.create(name)
    trace.finalize()
    return trace


def test_memory_backend_round_trip() -> None:
    storage: StorageBackend = InMemoryStorage()
    trace = _finalized("demo")
    storage.save_trace(trace)
    loaded = storage.load_trace(trace.id)
    assert loaded.id == trace.id
    assert loaded.name == "demo"
    summaries = storage.list_traces(ListFilter(name_prefix="de"))
    assert len(summaries) == 1
    storage.delete_trace(trace.id)
    with pytest.raises(StorageError):
        storage.load_trace(trace.id)
