"""Structured replay outcome reporting (AR-065)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

__all__ = ["ReplayResult"]


@dataclass(slots=True)
class ReplayResult:
    """Machine-readable summary of a replay session.

    Diagnostics intentionally omit request/response payloads so secrets that
    survived recording are not re-emitted in CI logs.
    """

    success: bool
    matched: int = 0
    missing: int = 0
    extra: int = 0
    errors: list[str] = field(default_factory=list)
    matched_keys: list[str] = field(default_factory=list)
    missing_keys: list[str] = field(default_factory=list)
    unused_keys: list[str] = field(default_factory=list)
    duration_ms: float | None = None
    trace_id: str | None = None
    allow_live: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "matched": self.matched,
            "missing": self.missing,
            "extra": self.extra,
            "errors": list(self.errors),
            "matched_keys": list(self.matched_keys),
            "missing_keys": list(self.missing_keys),
            "unused_keys": list(self.unused_keys),
            "duration_ms": self.duration_ms,
            "trace_id": self.trace_id,
            "allow_live": self.allow_live,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ReplayResult:
        errors = data.get("errors", [])
        if not isinstance(errors, Sequence) or isinstance(errors, str | bytes):
            raise TypeError("errors must be a sequence of strings")
        return cls(
            success=bool(data.get("success", False)),
            matched=int(data.get("matched", 0)),
            missing=int(data.get("missing", 0)),
            extra=int(data.get("extra", 0)),
            errors=[str(item) for item in errors],
            matched_keys=[str(item) for item in data.get("matched_keys", [])],
            missing_keys=[str(item) for item in data.get("missing_keys", [])],
            unused_keys=[str(item) for item in data.get("unused_keys", [])],
            duration_ms=(
                None if data.get("duration_ms") is None else float(data["duration_ms"])
            ),
            trace_id=None if data.get("trace_id") is None else str(data["trace_id"]),
            allow_live=bool(data.get("allow_live", False)),
        )
