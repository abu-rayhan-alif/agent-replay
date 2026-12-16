"""Public exception hierarchy for AgentReplay.

Library code should raise these typed errors instead of bare ``Exception``.
Callers can catch :class:`AgentReplayError` for any AgentReplay failure, or a
more specific subclass when handling a single subsystem.
"""

from __future__ import annotations

__all__ = [
    "AgentReplayError",
    "ConfigError",
    "EvaluationError",
    "InstrumentationError",
    "ReplayError",
    "StorageError",
]


class AgentReplayError(Exception):
    """Base error for all AgentReplay library failures."""


class ConfigError(AgentReplayError, ValueError):
    """Invalid configuration or environment settings.

    Also subclasses ``ValueError`` so existing ``except ValueError`` handlers
    continue to work with configuration validation failures.
    """


class StorageError(AgentReplayError):
    """Persistence and storage backend failures."""


class ReplayError(AgentReplayError):
    """Replay session, matching, or offline-guard failures."""


class EvaluationError(AgentReplayError):
    """Evaluator execution or aggregation failures."""


class InstrumentationError(AgentReplayError):
    """Decorator, tool-wrapper, or instrumentation failures."""
