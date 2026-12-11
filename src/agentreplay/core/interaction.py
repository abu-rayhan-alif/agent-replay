"""External interaction records for replay (AR-013)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from agentreplay.core.schema import SCHEMA_VERSION
from agentreplay.core.timeutil import ensure_utc, parse_datetime, utc_now
from agentreplay.core.types import SpanKind, coerce_span_kind
from agentreplay.exceptions import AgentReplayError

__all__ = [
    "REDACTION_MARKER",
    "InteractionKind",
    "InteractionRecord",
    "build_match_key",
]

REDACTION_MARKER: str = "***REDACTED***"


class InteractionKind(StrEnum):
    """Kind of external interaction captured for replay."""

    LLM = "llm"
    TOOL = "tool"
    HTTP = "http"
    CUSTOM = "custom"


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
        ensure_ascii=False,
    )


_DEFAULT_EXCLUDE_FIELDS: frozenset[str] = frozenset(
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


def _strip_match_fields(value: object) -> object:
    if isinstance(value, dict):
        return {
            str(key): _strip_match_fields(item)
            for key, item in value.items()
            if str(key) not in _DEFAULT_EXCLUDE_FIELDS
        }
    if isinstance(value, list):
        return [_strip_match_fields(item) for item in value]
    if isinstance(value, tuple):
        return [_strip_match_fields(item) for item in value]
    return value


def build_match_key(
    *,
    kind: InteractionKind | SpanKind | str,
    name: str,
    request: object,
) -> str:
    """Build a stable match key from kind, name, and normalized request.

    The hash is SHA-256 over canonical JSON so identical logical calls collide
    across platforms. Noisy fields (timestamps, request ids, …) are omitted.
    Replay-time overrides live in :mod:`agentreplay.replay.matching`.
    """
    kind_value = str(kind).strip().lower()
    if isinstance(kind, InteractionKind):
        kind_value = kind.value
    elif isinstance(kind, SpanKind):
        kind_value = {
            SpanKind.LLM: "llm",
            SpanKind.TOOL: "tool",
            SpanKind.CUSTOM: "custom",
            SpanKind.RETRIEVAL: "custom",
            SpanKind.CHAIN: "custom",
        }[kind]
    cleaned_name = name.strip()
    if not cleaned_name:
        raise AgentReplayError("Interaction name must not be empty for match_key.")
    normalized = _strip_match_fields(request)
    digest = hashlib.sha256(
        f"{kind_value}|{cleaned_name}|{_canonical_json(normalized)}".encode()
    ).hexdigest()
    return f"{kind_value}:{cleaned_name}:{digest}"


@dataclass(slots=True)
class InteractionRecord:
    """Request/response pair captured during recording for later replay."""

    id: str
    span_id: str
    kind: InteractionKind
    name: str
    request: Any
    response: Any
    match_key: str
    recorded_at: datetime
    redacted: bool = False
    redaction_markers: list[str] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION
    attributes: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        *,
        span_id: str,
        name: str,
        request: Any,
        response: Any = None,
        kind: InteractionKind | SpanKind | str = InteractionKind.TOOL,
        match_key: str | None = None,
        recorded_at: datetime | None = None,
        interaction_id: str | None = None,
        redacted: bool = False,
        redaction_markers: list[str] | None = None,
        attributes: Mapping[str, Any] | None = None,
    ) -> InteractionRecord:
        """Create an interaction, computing ``match_key`` when omitted."""
        cleaned_span = str(span_id).strip()
        if not cleaned_span:
            raise AgentReplayError("Interaction span_id must not be empty.")
        cleaned_name = name.strip()
        if not cleaned_name:
            raise AgentReplayError("Interaction name must not be empty.")
        interaction_kind = _coerce_interaction_kind(kind)
        key = match_key or build_match_key(
            kind=interaction_kind, name=cleaned_name, request=request
        )
        if not str(key).strip():
            raise AgentReplayError("Interaction match_key must not be empty.")
        return cls(
            id=interaction_id or str(uuid4()),
            span_id=cleaned_span,
            kind=interaction_kind,
            name=cleaned_name,
            request=request,
            response=response,
            match_key=str(key),
            recorded_at=ensure_utc(recorded_at or utc_now()),
            redacted=redacted,
            redaction_markers=list(redaction_markers or []),
            attributes=dict(attributes or {}),
        )

    def mark_redacted(self, *markers: str) -> None:
        """Flag the record as redacted and append marker labels."""
        self.redacted = True
        for marker in markers:
            label = marker.strip() or REDACTION_MARKER
            if label not in self.redaction_markers:
                self.redaction_markers.append(label)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly dictionary (no pickle)."""
        return {
            "id": self.id,
            "span_id": self.span_id,
            "kind": str(self.kind),
            "name": self.name,
            "request": self.request,
            "response": self.response,
            "match_key": self.match_key,
            "recorded_at": self.recorded_at.isoformat(),
            "redacted": self.redacted,
            "redaction_markers": list(self.redaction_markers),
            "schema_version": self.schema_version,
            "attributes": dict(self.attributes),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> InteractionRecord:
        """Build an InteractionRecord from :meth:`to_dict` output."""
        required = (
            "id",
            "span_id",
            "kind",
            "name",
            "request",
            "match_key",
            "recorded_at",
        )
        for key in required:
            if key not in data:
                raise AgentReplayError(
                    f"InteractionRecord payload missing required key: {key}"
                )
        markers = data.get("redaction_markers", [])
        if not isinstance(markers, list):
            raise AgentReplayError("redaction_markers must be a list.")
        attributes = data.get("attributes", {})
        if not isinstance(attributes, Mapping):
            raise AgentReplayError("attributes must be a mapping.")
        return cls(
            id=str(data["id"]),
            span_id=str(data["span_id"]),
            kind=_coerce_interaction_kind(data["kind"]),
            name=str(data["name"]),
            request=data["request"],
            response=data.get("response"),
            match_key=str(data["match_key"]),
            recorded_at=parse_datetime(data["recorded_at"], field_name="recorded_at"),
            redacted=bool(data.get("redacted", False)),
            redaction_markers=[str(item) for item in markers],
            schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
            attributes=dict(attributes),
        )


def _coerce_interaction_kind(
    value: InteractionKind | SpanKind | str,
) -> InteractionKind:
    if isinstance(value, InteractionKind):
        return value
    if isinstance(value, SpanKind):
        mapping = {
            SpanKind.LLM: InteractionKind.LLM,
            SpanKind.TOOL: InteractionKind.TOOL,
            SpanKind.CUSTOM: InteractionKind.CUSTOM,
            SpanKind.RETRIEVAL: InteractionKind.CUSTOM,
            SpanKind.CHAIN: InteractionKind.CUSTOM,
        }
        return mapping[value]
    raw = str(value).strip().lower()
    try:
        return InteractionKind(raw)
    except ValueError:
        # Allow span-kind strings to map when possible.
        try:
            return _coerce_interaction_kind(coerce_span_kind(raw))
        except AgentReplayError as exc:
            raise AgentReplayError(
                f"Invalid interaction kind: {value!r}. "
                f"Expected one of {[k.value for k in InteractionKind]}."
            ) from exc
