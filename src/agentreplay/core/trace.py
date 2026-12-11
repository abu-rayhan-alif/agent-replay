"""Trace model and lifecycle helpers.

A :class:`Trace` represents one agent execution with metadata, timing, status,
attributes, and an ordered list of child spans. Serialization is JSON-friendly
and never uses pickle.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

from agentreplay.core.schema import SCHEMA_VERSION, validate_schema_version
from agentreplay.core.timeutil import ensure_utc, parse_datetime, utc_now
from agentreplay.core.types import Status, coerce_status
from agentreplay.exceptions import AgentReplayError

# Backward-compatible alias (AR-012 consolidates on Status).
TraceStatus = Status

__all__ = [
    "SCHEMA_VERSION",
    "Trace",
    "TraceStatus",
]


def _serialize_span(span: object) -> dict[str, Any]:
    if isinstance(span, Mapping):
        return dict(span)
    to_dict = getattr(span, "to_dict", None)
    if callable(to_dict):
        data = to_dict()
        if isinstance(data, Mapping):
            return dict(data)
    raise AgentReplayError(
        "Trace spans must be mappings or objects with to_dict(); "
        f"got {type(span).__name__}"
    )


def _deserialize_span_item(item: object) -> Any:
    """Hydrate Span objects when the payload is a full span mapping."""
    if isinstance(item, Mapping):
        from agentreplay.core.span import Span, looks_like_span_dict

        if looks_like_span_dict(item):
            return Span.from_dict(item)
        return dict(item)
    return item


def _deserialize_interaction_item(item: object) -> Any:
    """Hydrate InteractionRecord objects when possible."""
    if isinstance(item, Mapping):
        from agentreplay.core.interaction import InteractionRecord
        from agentreplay.exceptions import AgentReplayError as _ARErr

        try:
            return InteractionRecord.from_dict(item)
        except _ARErr:
            return dict(item)
    return item


@dataclass(slots=True)
class Trace:
    """One agent execution record.

    Mutable until :meth:`finalize`, after which structural fields become
    immutable for practical purposes (further mutation raises
    :class:`~agentreplay.exceptions.AgentReplayError`).
    """

    id: str
    name: str
    started_at: datetime
    ended_at: datetime | None = None
    status: Status = Status.UNSET
    attributes: dict[str, Any] = field(default_factory=dict)
    spans: list[Any] = field(default_factory=list)
    interactions: list[Any] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION
    _finalized: bool = field(default=False, repr=False, compare=False)

    @classmethod
    def create(
        cls,
        name: str,
        *,
        attributes: Mapping[str, Any] | None = None,
        trace_id: str | None = None,
        started_at: datetime | None = None,
        schema_version: int = SCHEMA_VERSION,
    ) -> Trace:
        """Create a new open trace."""
        cleaned = name.strip()
        if not cleaned:
            raise AgentReplayError("Trace name must not be empty.")
        validate_schema_version(schema_version)
        return cls(
            id=trace_id or str(uuid4()),
            name=cleaned,
            started_at=ensure_utc(started_at or utc_now()),
            attributes=dict(attributes or {}),
            schema_version=schema_version,
        )

    @property
    def finalized(self) -> bool:
        """Return True when the trace has been finalized."""
        return self._finalized

    def _ensure_open(self) -> None:
        if self._finalized:
            raise AgentReplayError(
                f"Trace {self.id!r} is finalized and cannot be modified."
            )

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a single attribute on an open trace."""
        self._ensure_open()
        if not key or not str(key).strip():
            raise AgentReplayError("Attribute key must not be empty.")
        self.attributes[str(key)] = value

    def update_attributes(self, values: Mapping[str, Any]) -> None:
        """Merge attributes into an open trace."""
        self._ensure_open()
        for key, value in values.items():
            self.set_attribute(str(key), value)

    def add_span(self, span: Any) -> None:
        """Append a child span (object or mapping) to an open trace."""
        self._ensure_open()
        self.spans.append(span)

    def add_interaction(self, interaction: Any) -> None:
        """Append an InteractionRecord (or mapping) to an open trace."""
        self._ensure_open()
        self.interactions.append(interaction)

    def mark_error(self, *, attributes: Mapping[str, Any] | None = None) -> None:
        """Mark an open trace as errored without finalizing."""
        self._ensure_open()
        self.status = Status.ERROR
        if attributes:
            self.update_attributes(attributes)

    def finalize(
        self,
        *,
        status: Status | str | None = None,
        ended_at: datetime | None = None,
    ) -> None:
        """Finalize the trace. Re-finalize raises an error."""
        self._ensure_open()
        final_status: Status
        if status is None:
            final_status = Status.OK if self.status is Status.UNSET else self.status
        else:
            final_status = coerce_status(status)
        self.status = final_status
        self.ended_at = ensure_utc(ended_at or utc_now())
        if self.ended_at < self.started_at:
            raise AgentReplayError(
                "Trace ended_at must not be earlier than started_at."
            )
        self._finalized = True

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly dictionary (no pickle)."""
        return {
            "id": self.id,
            "name": self.name,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "status": str(self.status),
            "attributes": dict(self.attributes),
            "spans": [_serialize_span(span) for span in self.spans],
            "interactions": [_serialize_span(item) for item in self.interactions],
            "schema_version": self.schema_version,
            "finalized": self._finalized,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Trace:
        """Build a Trace from a mapping produced by :meth:`to_dict`."""
        required = ("id", "name", "started_at")
        for key in required:
            if key not in data:
                raise AgentReplayError(f"Trace payload missing required key: {key}")

        schema_version = validate_schema_version(
            data.get("schema_version", SCHEMA_VERSION)
        )

        attributes = data.get("attributes", {})
        if not isinstance(attributes, MutableMapping):
            raise AgentReplayError("Trace attributes must be a mapping.")

        spans_raw = data.get("spans", [])
        if not isinstance(spans_raw, list):
            raise AgentReplayError("Trace spans must be a list.")

        interactions_raw = data.get("interactions", [])
        if not isinstance(interactions_raw, list):
            raise AgentReplayError("Trace interactions must be a list.")

        ended_raw = data.get("ended_at")
        ended_at = (
            None
            if ended_raw is None
            else parse_datetime(ended_raw, field_name="ended_at")
        )

        trace = cls(
            id=str(data["id"]),
            name=str(data["name"]),
            started_at=parse_datetime(data["started_at"], field_name="started_at"),
            ended_at=ended_at,
            status=coerce_status(data.get("status", Status.UNSET)),
            attributes=dict(attributes),
            spans=[_deserialize_span_item(item) for item in spans_raw],
            interactions=[
                _deserialize_interaction_item(item) for item in interactions_raw
            ],
            schema_version=schema_version,
            _finalized=bool(data.get("finalized", ended_at is not None)),
        )
        if not str(trace.name).strip():
            raise AgentReplayError("Trace name must not be empty.")
        if trace.ended_at is not None and trace.ended_at < trace.started_at:
            raise AgentReplayError(
                "Trace ended_at must not be earlier than started_at."
            )
        return trace
