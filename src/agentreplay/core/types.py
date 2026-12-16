"""Shared status/kind/event types and attribute conventions (AR-012)."""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Final

from agentreplay.core.timeutil import ensure_utc, parse_datetime, utc_now
from agentreplay.exceptions import AgentReplayError

__all__ = [
    "ATTR_ERROR_TYPE",
    "ATTR_HTTP_METHOD",
    "ATTR_HTTP_STATUS",
    "ATTR_HTTP_URL",
    "ATTR_LLM_MODEL",
    "ATTR_LLM_PROVIDER",
    "ATTR_MATCH_KEY",
    "ATTR_REDACTED",
    "ATTR_TOOL_NAME",
    "RESERVED_ATTRIBUTE_KEYS",
    "Event",
    "SpanKind",
    "Status",
    "coerce_span_kind",
    "coerce_status",
]


class Status(StrEnum):
    """Shared lifecycle status for traces and spans."""

    UNSET = "unset"
    OK = "ok"
    ERROR = "error"


class SpanKind(StrEnum):
    """Classification of the unit of work represented by a span."""

    LLM = "llm"
    TOOL = "tool"
    RETRIEVAL = "retrieval"
    CHAIN = "chain"
    CUSTOM = "custom"


# Reserved attribute keys (namespaced). Prefer these over ad-hoc collisions.
ATTR_LLM_MODEL: Final[str] = "agentreplay.llm.model"
ATTR_LLM_PROVIDER: Final[str] = "agentreplay.llm.provider"
ATTR_TOOL_NAME: Final[str] = "agentreplay.tool.name"
ATTR_HTTP_METHOD: Final[str] = "agentreplay.http.method"
ATTR_HTTP_URL: Final[str] = "agentreplay.http.url"
ATTR_HTTP_STATUS: Final[str] = "agentreplay.http.status_code"
ATTR_MATCH_KEY: Final[str] = "agentreplay.match_key"
ATTR_REDACTED: Final[str] = "agentreplay.redacted"
ATTR_ERROR_TYPE: Final[str] = "agentreplay.error.type"

RESERVED_ATTRIBUTE_KEYS: Final[frozenset[str]] = frozenset(
    {
        ATTR_LLM_MODEL,
        ATTR_LLM_PROVIDER,
        ATTR_TOOL_NAME,
        ATTR_HTTP_METHOD,
        ATTR_HTTP_URL,
        ATTR_HTTP_STATUS,
        ATTR_MATCH_KEY,
        ATTR_REDACTED,
        ATTR_ERROR_TYPE,
    }
)


@dataclass(slots=True)
class Event:
    """A timed event attached to a span (or future trace-level notes)."""

    name: str
    timestamp: datetime
    attributes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
            "attributes": dict(self.attributes),
        }

    @classmethod
    def create(
        cls,
        name: str,
        *,
        attributes: Mapping[str, Any] | None = None,
        timestamp: datetime | None = None,
    ) -> Event:
        cleaned = name.strip()
        if not cleaned:
            raise AgentReplayError("Event name must not be empty.")
        return cls(
            name=cleaned,
            timestamp=ensure_utc(timestamp or utc_now()),
            attributes=dict(attributes or {}),
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Event:
        if "name" not in data or "timestamp" not in data:
            raise AgentReplayError("Event requires name and timestamp.")
        attributes = data.get("attributes", {})
        if not isinstance(attributes, MutableMapping):
            raise AgentReplayError("Event attributes must be a mapping.")
        name = str(data["name"]).strip()
        if not name:
            raise AgentReplayError("Event name must not be empty.")
        return cls(
            name=name,
            timestamp=parse_datetime(data["timestamp"], field_name="timestamp"),
            attributes=dict(attributes),
        )


def coerce_status(value: Status | str) -> Status:
    """Parse a status enum from ``Status`` or string."""
    if isinstance(value, Status):
        return value
    try:
        return Status(str(value).strip().lower())
    except ValueError as exc:
        raise AgentReplayError(
            f"Invalid status: {value!r}. Expected one of {[s.value for s in Status]}."
        ) from exc


def coerce_span_kind(value: SpanKind | str) -> SpanKind:
    """Parse a span kind from ``SpanKind`` or string."""
    if isinstance(value, SpanKind):
        return value
    try:
        return SpanKind(str(value).strip().lower())
    except ValueError as exc:
        raise AgentReplayError(
            f"Invalid span kind: {value!r}. "
            f"Expected one of {[k.value for k in SpanKind]}."
        ) from exc
