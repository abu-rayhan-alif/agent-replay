"""Unit tests for schema versioning (AR-014)."""

from __future__ import annotations

import pytest

from agentreplay import SCHEMA_VERSION, Trace, validate_schema_version
from agentreplay.core.schema import CURRENT_SCHEMA_VERSION, SUPPORTED_SCHEMA_VERSIONS
from agentreplay.exceptions import StorageError
from agentreplay.storage.base import validate_schema_version as storage_validate


def test_current_schema_constants() -> None:
    assert SCHEMA_VERSION == 1
    assert CURRENT_SCHEMA_VERSION == 1
    assert frozenset({1}) == SUPPORTED_SCHEMA_VERSIONS
    assert validate_schema_version(1) == 1
    assert storage_validate is validate_schema_version


def test_unsupported_schema_version_raises_storage_error() -> None:
    with pytest.raises(StorageError, match="Unsupported schema_version"):
        validate_schema_version(99)
    with pytest.raises(StorageError, match="Invalid schema_version"):
        validate_schema_version("nope")


def test_trace_serialized_includes_schema_version() -> None:
    trace = Trace.create("v1")
    trace.finalize()
    payload = trace.to_dict()
    assert payload["schema_version"] == SCHEMA_VERSION


def test_trace_from_dict_rejects_unsupported_version() -> None:
    trace = Trace.create("legacy")
    trace.finalize()
    payload = trace.to_dict()
    payload["schema_version"] = 2
    with pytest.raises(StorageError, match="Unsupported schema_version"):
        Trace.from_dict(payload)
