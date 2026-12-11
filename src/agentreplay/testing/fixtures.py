"""Golden trace fixture load/save helpers (AR-090, AR-094)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from agentreplay.core.schema import validate_schema_version
from agentreplay.core.trace import Trace
from agentreplay.exceptions import StorageError
from agentreplay.storage.serialize import dumps_trace, loads_trace

__all__ = [
    "DEFAULT_FIXTURE_DIRNAME",
    "fixture_path",
    "load_trace_fixture",
    "save_trace_fixture",
    "scan_fixture_for_secrets",
]

DEFAULT_FIXTURE_DIRNAME = "fixtures"

# Conservative patterns for local guidance / CI guardrails (not a full secret scanner).
_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"(?i)(api[_-]?key|password|secret)\s*[\"']?\s*[:=]\s*[\"'][^\"']{8,}"),
)


def fixture_path(
    name: str,
    *,
    root: Path | str | None = None,
) -> Path:
    """Resolve a fixture file path for ``name`` (with or without ``.json``)."""
    cleaned = name.strip()
    if not cleaned:
        raise StorageError("Fixture name must not be empty.")
    filename = cleaned if cleaned.endswith(".json") else f"{cleaned}.json"
    base = (
        Path(root)
        if root is not None
        else Path.cwd() / "tests" / DEFAULT_FIXTURE_DIRNAME
    )
    path = (base / filename).expanduser().resolve()
    return path


def load_trace_fixture(
    name: str,
    *,
    root: Path | str | None = None,
) -> Trace:
    """Load a schema-versioned JSON golden trace.

    Raises :class:`StorageError` when the fixture is missing or the schema is
    unsupported. Never uses pickle.
    """
    path = fixture_path(name, root=root)
    if not path.is_file():
        raise StorageError(
            f"Missing baseline fixture: {path}. "
            "Create it with save_trace_fixture(..., update=True) or record a new golden."
        )
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise StorageError(f"Failed to read fixture {path}: {exc}") from exc
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise StorageError(f"Invalid fixture JSON in {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise StorageError(f"Fixture root must be an object: {path}")
    validate_schema_version(payload.get("schema_version"))
    return loads_trace(payload)


def save_trace_fixture(
    name: str,
    trace: Trace,
    *,
    root: Path | str | None = None,
    update: bool = False,
    allow_secrets: bool = False,
) -> Path:
    """Write a golden fixture. Requires ``update=True`` (never implicit).

    Refuses to overwrite existing goldens unless ``update`` is explicitly true.
    Scans for common secret patterns unless ``allow_secrets`` is set.
    """
    if not update:
        raise StorageError(
            "Refusing to write golden fixture without update=True. "
            "CI must never silently rewrite baselines."
        )
    if not trace.finalized:
        raise StorageError("Only finalized traces can be saved as fixtures.")
    path = fixture_path(name, root=root)
    text = dumps_trace(trace, indent=2)
    if not allow_secrets:
        findings = scan_fixture_for_secrets(text)
        if findings:
            raise StorageError(
                "Fixture appears to contain secrets; refuse to write. "
                f"Findings: {findings}. Pass allow_secrets=True only for local debugging."
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
    return path


def scan_fixture_for_secrets(text: str) -> list[str]:
    """Return human-readable findings for likely secrets in fixture text."""
    findings: list[str] = []
    for pattern in _SECRET_PATTERNS:
        match = pattern.search(text)
        if match:
            findings.append(f"{pattern.pattern!r} near {match.group(0)[:24]!r}")
    return findings
