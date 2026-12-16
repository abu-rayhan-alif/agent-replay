"""Offline network guard for replay sessions (AR-064)."""

from __future__ import annotations

import socket
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, cast

from agentreplay.exceptions import ReplayError
from agentreplay.logging_utils import get_logger

__all__ = ["offline_network_guard", "warn_allow_live"]

_logger = get_logger("replay.guard")


def warn_allow_live() -> None:
    """Emit a loud warning when live network is explicitly allowed."""
    warnings.warn(
        "AgentReplay allow_live=True: outbound network/API calls are permitted "
        "during replay. This breaks reproducibility and may incur cost.",
        UserWarning,
        stacklevel=2,
    )
    _logger.warning("replay allow_live enabled; offline guard disabled")


@contextmanager
def offline_network_guard(*, enabled: bool = True) -> Iterator[None]:
    """Block outbound socket connects while ``enabled`` is true.

    This is a fail-closed safety net for accidental live HTTP/SDK calls during
    offline replay. It is not a full sandbox; prefer recorded interactions via
    the mocking layer as the primary control.
    """
    if not enabled:
        yield
        return

    original_connect = socket.socket.connect
    original_create = socket.create_connection

    def _blocked_connect(self: socket.socket, *args: Any, **kwargs: Any) -> None:
        raise ReplayError(
            "Outbound network connection blocked during offline replay. "
            "Recorded interactions must satisfy this call, or set "
            "allow_live=True explicitly (dangerous)."
        )

    def _blocked_create_connection(*args: Any, **kwargs: Any) -> socket.socket:
        raise ReplayError(
            "Outbound network connection blocked during offline replay. "
            "Recorded interactions must satisfy this call, or set "
            "allow_live=True explicitly (dangerous)."
        )

    # setattr avoids mypy method-assign errors on socket.socket.connect.
    setattr(socket.socket, "connect", cast(Any, _blocked_connect))  # noqa: B010
    setattr(socket, "create_connection", cast(Any, _blocked_create_connection))  # noqa: B010
    try:
        yield
    finally:
        setattr(socket.socket, "connect", original_connect)  # noqa: B010
        setattr(socket, "create_connection", original_create)  # noqa: B010
