"""Schema versioning for persisted AgentReplay documents (AR-014)."""

from __future__ import annotations

from typing import Final

from agentreplay.exceptions import StorageError

CURRENT_SCHEMA_VERSION: Final[int] = 1
SUPPORTED_SCHEMA_VERSIONS: Final[frozenset[int]] = frozenset({CURRENT_SCHEMA_VERSION})

# Backward-compatible alias used by Trace and public exports.
SCHEMA_VERSION: Final[int] = CURRENT_SCHEMA_VERSION

__all__ = [
    "CURRENT_SCHEMA_VERSION",
    "SCHEMA_VERSION",
    "SUPPORTED_SCHEMA_VERSIONS",
    "validate_schema_version",
]


def validate_schema_version(version: object) -> int:
    """Validate a persisted document schema version.

    Returns the normalized integer version. Raises :class:`StorageError` when
    the version is missing, malformed, or unsupported.
    """
    if isinstance(version, bool) or not isinstance(version, int | str):
        raise StorageError(
            f"Invalid schema_version: {version!r} (expected an integer)."
        )
    try:
        normalized = int(version)
    except (TypeError, ValueError) as exc:
        raise StorageError(
            f"Invalid schema_version: {version!r} (expected an integer)."
        ) from exc
    if normalized not in SUPPORTED_SCHEMA_VERSIONS:
        raise StorageError(
            f"Unsupported schema_version: {normalized}. "
            f"Supported versions: {sorted(SUPPORTED_SCHEMA_VERSIONS)}. "
            f"Current writer version: {CURRENT_SCHEMA_VERSION}."
        )
    return normalized
