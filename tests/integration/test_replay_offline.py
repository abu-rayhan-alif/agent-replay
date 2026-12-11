"""Integration: offline guard blocks live network during replay (AR-064)."""

from __future__ import annotations

import socket
import warnings

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import ReplayError
from agentreplay.replay import ReplaySession, offline_network_guard


def test_offline_guard_blocks_socket_connect() -> None:
    with offline_network_guard(enabled=True):
        with pytest.raises(ReplayError, match="blocked"):
            socket.create_connection(("example.com", 80), timeout=0.1)


def test_replay_session_blocks_network_by_default() -> None:
    recorder = Recorder()
    with recorder.trace("net") as trace:
        with recorder.span("s"):
            pass
    with ReplaySession.from_trace(trace):
        with pytest.raises(ReplayError, match="blocked"):
            socket.create_connection(("127.0.0.1", 1), timeout=0.1)


def test_allow_live_warns_and_disables_guard() -> None:
    recorder = Recorder()
    with recorder.trace("live") as trace:
        with recorder.span("s"):
            pass
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with ReplaySession.from_trace(trace, allow_live=True):
            # Guard disabled — connect may still fail for other reasons; we only
            # assert the warning and that ReplayError is not raised by the guard.
            assert any(issubclass(w.category, UserWarning) for w in caught)
            try:
                socket.create_connection(("127.0.0.1", 1), timeout=0.05)
            except OSError:
                pass
            except ReplayError as exc:  # pragma: no cover - must not happen
                pytest.fail(f"offline guard should be off: {exc}")
