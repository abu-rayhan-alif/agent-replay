"""Safe JSON serialization for traces (AR-031). Never uses pickle."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import UUID

from agentreplay.core.schema import SCHEMA_VERSION, validate_schema_version
from agentreplay.core.trace import Trace
from agentreplay.exceptions import StorageError

__all__ = [
    "dumps_trace",
    "loads_trace",
    "trace_to_jsonable",
]


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, UUID | Path):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, set | frozenset):
        raise StorageError(
            f"Unsupported type for trace JSON serialization: {type(value).__name__}"
        )
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return _jsonable(to_dict())
    raise StorageError(
        f"Unsupported type for trace JSON serialization: {type(value).__name__}"
    )


def trace_to_jsonable(trace: Trace) -> dict[str, Any]:
    """Convert a Trace to a JSON-serializable dict including schema_version."""
    payload = _jsonable(trace.to_dict())
    if not isinstance(payload, dict):
        raise StorageError("Trace serialization did not produce a mapping.")
    payload["schema_version"] = int(payload.get("schema_version", SCHEMA_VERSION))
    validate_schema_version(payload["schema_version"])
    return payload


def dumps_trace(trace: Trace, *, indent: int | None = 2) -> str:
    """Serialize a Trace to a JSON string (sorted keys for stability)."""
    return json.dumps(
        trace_to_jsonable(trace),
        indent=indent,
        sort_keys=True,
        ensure_ascii=False,
    )


def loads_trace(raw: str | bytes | Mapping[str, Any]) -> Trace:
    """Deserialize a Trace from JSON text or a mapping."""
    if isinstance(raw, Mapping):
        data = dict(raw)
    else:
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StorageError(f"Invalid trace JSON: {exc}") from exc
        if not isinstance(loaded, Mapping):
            raise StorageError("Trace JSON root must be an object.")
        data = dict(loaded)
    validate_schema_version(data.get("schema_version", SCHEMA_VERSION))
    return Trace.from_dict(data)
