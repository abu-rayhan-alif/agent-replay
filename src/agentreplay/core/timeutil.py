"""UTC datetime helpers for core models."""

from __future__ import annotations

from datetime import UTC, datetime

from agentreplay.exceptions import AgentReplayError


def utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Normalize ``value`` to timezone-aware UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def parse_datetime(raw: object, *, field_name: str) -> datetime:
    """Parse an ISO-8601 string or datetime into UTC."""
    if isinstance(raw, datetime):
        return ensure_utc(raw)
    if isinstance(raw, str):
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise AgentReplayError(
                f"Invalid datetime for {field_name}: {raw!r}"
            ) from exc
        return ensure_utc(parsed)
    raise AgentReplayError(
        f"Invalid datetime for {field_name}: expected str or datetime, "
        f"got {type(raw).__name__}"
    )
