"""Replay engine for recorded external interactions."""

from __future__ import annotations

from agentreplay.replay.catalog import DuplicateMatchKeyPolicy, InteractionCatalog
from agentreplay.replay.guard import offline_network_guard, warn_allow_live
from agentreplay.replay.matching import (
    DEFAULT_EXCLUDE_FIELDS,
    compute_match_key,
    normalize_request,
)
from agentreplay.replay.mock import replay_external, require_replay_response
from agentreplay.replay.result import ReplayResult
from agentreplay.replay.session import (
    ReplaySession,
    get_active_replay_session,
    replay_trace,
    reset_active_replay_session,
)

__all__ = [
    "DEFAULT_EXCLUDE_FIELDS",
    "DuplicateMatchKeyPolicy",
    "InteractionCatalog",
    "ReplayResult",
    "ReplaySession",
    "compute_match_key",
    "get_active_replay_session",
    "normalize_request",
    "offline_network_guard",
    "replay_external",
    "replay_trace",
    "require_replay_response",
    "reset_active_replay_session",
    "warn_allow_live",
]
