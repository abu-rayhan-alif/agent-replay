"""Internal logging helpers for AgentReplay.

Provides a dedicated ``agentreplay`` logger namespace with safe defaults:
library code must not dump agent payloads at INFO (or above), and DEBUG
payload logging is gated by :class:`~agentreplay.config.AgentReplayConfig`.

This module is intentionally **not** part of the public ``agentreplay.__all__``
surface; import it as ``agentreplay.logging_utils`` from library code.
"""

from __future__ import annotations

import logging
from typing import Final

from agentreplay.config import AgentReplayConfig

LOGGER_NAME: Final[str] = "agentreplay"

__all__ = [
    "LOGGER_NAME",
    "apply_config",
    "debug_logging_enabled",
    "get_logger",
    "log_payload_debug",
    "payload_summary",
]


def get_logger(name: str | None = None) -> logging.Logger:
    """Return the library logger or a child under ``agentreplay.*``.

    Parameters
    ----------
    name:
        Optional child suffix (e.g. ``"recorder"`` → ``agentreplay.recorder``)
        or a full name already prefixed with ``agentreplay``.
    """
    if name is None or name == LOGGER_NAME:
        return logging.getLogger(LOGGER_NAME)
    if name.startswith(f"{LOGGER_NAME}."):
        return logging.getLogger(name)
    return logging.getLogger(f"{LOGGER_NAME}.{name}")


def apply_config(config: AgentReplayConfig) -> None:
    """Apply ``config.log_level`` to the root ``agentreplay`` logger.

    Does not attach handlers (applications own handler configuration) and never
    enables network logging.
    """
    level = _level_from_name(config.log_level)
    get_logger().setLevel(level)


def debug_logging_enabled(config: AgentReplayConfig) -> bool:
    """Return True when config permits DEBUG (or NOTSET) library logging."""
    return _level_from_name(config.log_level) <= logging.DEBUG


def payload_summary(payload: object) -> str:
    """Return a non-secret summary of ``payload`` (no raw values).

    Designed for log lines so accidental INFO/DEBUG logging cannot print API
    keys, prompts, or tool outputs by default.
    """
    if payload is None:
        return "<None>"
    if isinstance(payload, dict):
        keys = sorted(str(key) for key in payload)
        return f"<dict n={len(payload)} keys={keys!r}>"
    if isinstance(payload, list | tuple | set | frozenset):
        return f"<{type(payload).__name__} n={len(payload)}>"
    if isinstance(payload, str | bytes | bytearray):
        return f"<{type(payload).__name__} len={len(payload)}>"
    return f"<{type(payload).__name__}>"


def log_payload_debug(
    logger: logging.Logger,
    message: str,
    payload: object,
    *,
    config: AgentReplayConfig,
) -> None:
    """Log a payload **summary** at DEBUG only when config enables debug.

    Never logs at INFO or higher. Never writes raw payload values by default.
    """
    if not debug_logging_enabled(config):
        return
    if not logger.isEnabledFor(logging.DEBUG):
        return
    logger.debug("%s %s", message, payload_summary(payload))


def _level_from_name(name: str) -> int:
    mapping = logging.getLevelNamesMapping()
    try:
        return mapping[name.upper()]
    except KeyError:
        # Config validation should prevent this; fall back safely.
        return logging.WARNING
