"""Sensitive-data redaction helpers (AR-100, AR-101)."""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from agentreplay.core.interaction import REDACTION_MARKER

__all__ = [
    "DEFAULT_FIELD_DENYLIST",
    "DEFAULT_VALUE_PATTERNS",
    "RedactionPolicy",
    "default_policy",
    "redact",
]

DEFAULT_FIELD_DENYLIST: Final[frozenset[str]] = frozenset(
    {
        "api_key",
        "apikey",
        "authorization",
        "access_token",
        "refresh_token",
        "id_token",
        "client_secret",
        "password",
        "passwd",
        "secret",
        "token",
        "private_key",
        "ssh_key",
        "credential",
        "credentials",
    }
)

DEFAULT_VALUE_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"\bsk-[A-Za-z0-9]{10,}\b"),
    re.compile(r"(?i)\bapi[_-]?key\s*[:=]\s*['\"]?([^\s'\"]+)"),
)


@dataclass(frozen=True, slots=True)
class RedactionPolicy:
    """Policy controlling how payloads are masked before persistence."""

    enabled: bool = True
    field_denylist: frozenset[str] = field(
        default_factory=lambda: DEFAULT_FIELD_DENYLIST
    )
    value_patterns: tuple[re.Pattern[str], ...] = DEFAULT_VALUE_PATTERNS
    field_allowlist: frozenset[str] = field(default_factory=frozenset)
    mask: str = REDACTION_MARKER

    def merge(
        self,
        *,
        extra_fields: Sequence[str] | None = None,
        enabled: bool | None = None,
    ) -> RedactionPolicy:
        """Return a new policy with optional overrides."""
        fields = set(self.field_denylist)
        if extra_fields:
            fields.update(f.strip().lower() for f in extra_fields if f.strip())
        return RedactionPolicy(
            enabled=self.enabled if enabled is None else enabled,
            field_denylist=frozenset(fields),
            value_patterns=self.value_patterns,
            field_allowlist=self.field_allowlist,
            mask=self.mask,
        )


def default_policy() -> RedactionPolicy:
    """Return the built-in safe default policy."""
    return RedactionPolicy()


def redact(payload: Any, policy: RedactionPolicy | None = None) -> Any:
    """Return a redacted deep copy of ``payload`` without mutating the input."""
    active = policy if policy is not None else default_policy()
    if not active.enabled:
        return copy.deepcopy(payload)
    return _redact_value(copy.deepcopy(payload), active, field_name=None)


def _normalize_field(name: str | None) -> str | None:
    if name is None:
        return None
    return str(name).strip().lower()


def _field_is_sensitive(field_name: str | None, policy: RedactionPolicy) -> bool:
    key = _normalize_field(field_name)
    if key is None:
        return False
    if key in policy.field_allowlist:
        return False
    if key in policy.field_denylist:
        return True
    # Match suffix forms like "x-api-key" / "openai_api_key".
    return any(
        key == denied or key.endswith(f"_{denied}") or key.endswith(f"-{denied}")
        for denied in policy.field_denylist
    )


def _redact_string(value: str, policy: RedactionPolicy) -> str:
    redacted = value
    for pattern in policy.value_patterns:
        redacted = pattern.sub(policy.mask, redacted)
    return redacted


def _redact_value(
    value: Any, policy: RedactionPolicy, *, field_name: str | None
) -> Any:
    if _field_is_sensitive(field_name, policy):
        return policy.mask
    if isinstance(value, Mapping):
        return {
            key: _redact_value(item, policy, field_name=str(key))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item, policy, field_name=field_name) for item in value]
    if isinstance(value, tuple):
        return tuple(
            _redact_value(item, policy, field_name=field_name) for item in value
        )
    if isinstance(value, str):
        return _redact_string(value, policy)
    return value
