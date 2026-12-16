"""Span model and lifecycle helpers.

A :class:`Span` is a unit of work inside a :class:`~agentreplay.core.trace.Trace`
(for example an LLM call, tool invocation, or retrieval step). Serialization is
JSON-friendly and never uses pickle.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

from agentreplay.core.timeutil import ensure_utc, parse_datetime, utc_now
from agentreplay.core.types import (
    Event,
    SpanKind,
    Status,
    coerce_span_kind,
    coerce_status,
)
from agentreplay.exceptions import AgentReplayError

# Backward-compatible aliases (AR-012 consolidates on Status/Event/SpanKind).
SpanStatus = Status
SpanEvent = Event

__all__ = [
    "Span",
    "SpanError",
    "SpanEvent",
    "SpanKind",
    "SpanStatus",
]


@dataclass(slots=True)
class SpanError:
    """Structured error payload attached to a failed span."""

    message: str
    type: str | None = None
    stacktrace: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "message": self.message,
            "type": self.type,
            "stacktrace": self.stacktrace,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SpanError:
        if "message" not in data:
            raise AgentReplayError("SpanError requires message.")
        message = str(data["message"])
        if not message.strip():
            raise AgentReplayError("SpanError message must not be empty.")
        err_type = data.get("type")
        stacktrace = data.get("stacktrace")
        return cls(
            message=message,
            type=None if err_type is None else str(err_type),
            stacktrace=None if stacktrace is None else str(stacktrace),
        )


@dataclass(slots=True)
class Span:
    """A unit of work within a trace, with optional parent linkage."""

    id: str
    trace_id: str
    name: str
    kind: SpanKind
    started_at: datetime
    parent_span_id: str | None = None
    ended_at: datetime | None = None
    status: Status = Status.UNSET
    attributes: dict[str, Any] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)
    error: SpanError | None = None
    input: Any | None = None
    output: Any | None = None
    _finalized: bool = field(default=False, repr=False, compare=False)

    @classmethod
    def create(
        cls,
        name: str,
        *,
        trace_id: str,
        kind: SpanKind | str = SpanKind.CUSTOM,
        parent_span_id: str | None = None,
        attributes: Mapping[str, Any] | None = None,
        span_id: str | None = None,
        started_at: datetime | None = None,
        input: Any | None = None,
    ) -> Span:
        """Create a new open span bound to a trace."""
        cleaned = name.strip()
        if not cleaned:
            raise AgentReplayError("Span name must not be empty.")
        trace = str(trace_id).strip()
        if not trace:
            raise AgentReplayError("Span trace_id must not be empty.")
        parent = None if parent_span_id is None else str(parent_span_id).strip()
        if parent_span_id is not None and not parent:
            raise AgentReplayError("parent_span_id must not be empty when set.")
        return cls(
            id=span_id or str(uuid4()),
            trace_id=trace,
            parent_span_id=parent,
            name=cleaned,
            kind=coerce_span_kind(kind),
            started_at=ensure_utc(started_at or utc_now()),
            attributes=dict(attributes or {}),
            input=input,
        )

    @property
    def finalized(self) -> bool:
        """Return True when the span has been ended/finalized."""
        return self._finalized

    def _ensure_open(self) -> None:
        if self._finalized:
            raise AgentReplayError(
                f"Span {self.id!r} is finalized and cannot be modified."
            )

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a single attribute on an open span."""
        self._ensure_open()
        if not key or not str(key).strip():
            raise AgentReplayError("Attribute key must not be empty.")
        self.attributes[str(key)] = value

    def update_attributes(self, values: Mapping[str, Any]) -> None:
        """Merge attributes into an open span."""
        self._ensure_open()
        for key, value in values.items():
            self.set_attribute(str(key), value)

    def set_input(self, value: Any) -> None:
        """Set the span input payload (open spans only)."""
        self._ensure_open()
        self.input = value

    def set_output(self, value: Any) -> None:
        """Set the span output payload (open spans only)."""
        self._ensure_open()
        self.output = value

    def add_event(
        self,
        name: str,
        *,
        attributes: Mapping[str, Any] | None = None,
        timestamp: datetime | None = None,
    ) -> Event:
        """Attach a named event to an open span."""
        self._ensure_open()
        event = Event.create(name, attributes=attributes, timestamp=timestamp)
        self.events.append(event)
        return event

    def record_error(
        self,
        message: str,
        *,
        type: str | None = None,
        stacktrace: str | None = None,
        attributes: Mapping[str, Any] | None = None,
    ) -> None:
        """Attach an error and mark status as ERROR without ending the span."""
        self._ensure_open()
        cleaned = message.strip()
        if not cleaned:
            raise AgentReplayError("Span error message must not be empty.")
        self.error = SpanError(message=cleaned, type=type, stacktrace=stacktrace)
        self.status = Status.ERROR
        if attributes:
            self.update_attributes(attributes)

    def end(
        self,
        *,
        status: Status | str | None = None,
        ended_at: datetime | None = None,
        output: Any | None = None,
    ) -> None:
        """End/finalize the span. Further mutation raises :class:`AgentReplayError`."""
        self._ensure_open()
        if output is not None:
            self.output = output
        final_status: Status
        if status is None:
            final_status = Status.OK if self.status is Status.UNSET else self.status
        else:
            final_status = coerce_status(status)
        self.status = final_status
        self.ended_at = ensure_utc(ended_at or utc_now())
        if self.ended_at < self.started_at:
            raise AgentReplayError("Span ended_at must not be earlier than started_at.")
        self._finalized = True

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly dictionary (no pickle)."""
        return {
            "id": self.id,
            "trace_id": self.trace_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "kind": str(self.kind),
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "status": str(self.status),
            "attributes": dict(self.attributes),
            "events": [event.to_dict() for event in self.events],
            "error": None if self.error is None else self.error.to_dict(),
            "input": self.input,
            "output": self.output,
            "finalized": self._finalized,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Span:
        """Build a Span from a mapping produced by :meth:`to_dict`."""
        required = ("id", "trace_id", "name", "kind", "started_at")
        for key in required:
            if key not in data:
                raise AgentReplayError(f"Span payload missing required key: {key}")

        attributes = data.get("attributes", {})
        if not isinstance(attributes, MutableMapping):
            raise AgentReplayError("Span attributes must be a mapping.")

        events_raw = data.get("events", [])
        if not isinstance(events_raw, list):
            raise AgentReplayError("Span events must be a list.")
        events = [
            item if isinstance(item, Event) else Event.from_dict(item)
            for item in events_raw
        ]

        error_raw = data.get("error")
        error: SpanError | None
        if error_raw is None:
            error = None
        elif isinstance(error_raw, SpanError):
            error = error_raw
        elif isinstance(error_raw, Mapping):
            error = SpanError.from_dict(error_raw)
        else:
            raise AgentReplayError("Span error must be a mapping or null.")

        ended_raw = data.get("ended_at")
        ended_at = (
            None
            if ended_raw is None
            else parse_datetime(ended_raw, field_name="ended_at")
        )

        parent_raw = data.get("parent_span_id")
        parent_span_id = None if parent_raw is None else str(parent_raw)

        span = cls(
            id=str(data["id"]),
            trace_id=str(data["trace_id"]),
            parent_span_id=parent_span_id,
            name=str(data["name"]),
            kind=coerce_span_kind(data["kind"]),
            started_at=parse_datetime(data["started_at"], field_name="started_at"),
            ended_at=ended_at,
            status=coerce_status(data.get("status", Status.UNSET)),
            attributes=dict(attributes),
            events=events,
            error=error,
            input=data.get("input"),
            output=data.get("output"),
            _finalized=bool(data.get("finalized", ended_at is not None)),
        )
        if not span.name.strip():
            raise AgentReplayError("Span name must not be empty.")
        if not span.trace_id.strip():
            raise AgentReplayError("Span trace_id must not be empty.")
        if span.ended_at is not None and span.ended_at < span.started_at:
            raise AgentReplayError("Span ended_at must not be earlier than started_at.")
        return span


def looks_like_span_dict(data: Mapping[str, Any]) -> bool:
    """Return True when ``data`` appears to be a full Span payload."""
    required = ("id", "trace_id", "name", "kind", "started_at")
    return all(key in data for key in required)
