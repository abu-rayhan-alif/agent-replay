"""Stable match-key generation for recorded interactions (AR-062)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from agentreplay.core.interaction import InteractionKind
from agentreplay.core.span import SpanKind
from agentreplay.core.types import coerce_span_kind
from agentreplay.exceptions import AgentReplayError, ReplayError

__all__ = [
    "DEFAULT_EXCLUDE_FIELDS",
    "canonical_json",
    "compute_match_key",
    "normalize_request",
]

# Noisy / volatile fields omitted from match hashes by default.
DEFAULT_EXCLUDE_FIELDS: frozenset[str] = frozenset(
    {
        "timestamp",
        "timestamps",
        "request_id",
        "req_id",
        "nonce",
        "trace_id",
        "span_id",
        "created_at",
        "recorded_at",
    }
)


def canonical_json(value: object) -> str:
    """Serialize ``value`` with sorted keys for stable hashing."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
        ensure_ascii=False,
    )


def normalize_request(
    request: object,
    *,
    exclude_fields: Sequence[str] = (),
) -> object:
    """Return a deep-copied request with excluded fields stripped."""
    excluded = {item.strip() for item in exclude_fields if str(item).strip()}
    excluded |= set(DEFAULT_EXCLUDE_FIELDS)
    return _strip_fields(request, excluded)


def compute_match_key(
    *,
    kind: InteractionKind | SpanKind | str,
    name: str,
    request: object,
    explicit_id: str | None = None,
    exclude_fields: Sequence[str] = (),
) -> str:
    """Build a stable match key (kind:name:hash) or an explicit override id.

    Dict key order does not affect the hash. ``explicit_id`` bypasses hashing
    entirely so instrumentation can pin a stable logical call id.
    """
    cleaned_name = name.strip()
    if not cleaned_name:
        raise ReplayError("Interaction name must not be empty for match_key.")
    kind_value = _kind_token(kind)
    if explicit_id is not None:
        override = explicit_id.strip()
        if not override:
            raise ReplayError("explicit match id must not be empty.")
        return f"{kind_value}:{cleaned_name}:id:{override}"

    normalized = normalize_request(request, exclude_fields=exclude_fields)
    digest = hashlib.sha256(
        f"{kind_value}|{cleaned_name}|{canonical_json(normalized)}".encode()
    ).hexdigest()
    return f"{kind_value}:{cleaned_name}:{digest}"


def _kind_token(kind: InteractionKind | SpanKind | str) -> str:
    if isinstance(kind, InteractionKind):
        return kind.value
    if isinstance(kind, SpanKind):
        mapping = {
            SpanKind.LLM: InteractionKind.LLM.value,
            SpanKind.TOOL: InteractionKind.TOOL.value,
            SpanKind.CUSTOM: InteractionKind.CUSTOM.value,
            SpanKind.RETRIEVAL: InteractionKind.CUSTOM.value,
            SpanKind.CHAIN: InteractionKind.CUSTOM.value,
        }
        return mapping[kind]
    raw = str(kind).strip().lower()
    try:
        return InteractionKind(raw).value
    except ValueError:
        try:
            return _kind_token(coerce_span_kind(raw))
        except AgentReplayError as exc:
            raise ReplayError(
                f"Invalid interaction kind for match_key: {kind!r}"
            ) from exc


def _strip_fields(value: object, excluded: set[str]) -> object:
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key)
            if key_text in excluded:
                continue
            result[key_text] = _strip_fields(item, excluded)
        return result
    if isinstance(value, list):
        return [_strip_fields(item, excluded) for item in value]
    if isinstance(value, tuple):
        return [_strip_fields(item, excluded) for item in value]
    return value
