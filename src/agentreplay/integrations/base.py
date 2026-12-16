"""Framework adapter protocol (AR-110)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

__all__ = ["Adapter", "AdapterInfo"]


@dataclass(frozen=True, slots=True)
class AdapterInfo:
    """Metadata describing an optional integration."""

    name: str
    extra: str
    package: str
    status: str
    notes: str = ""


@runtime_checkable
class Adapter(Protocol):
    """Minimal protocol for optional framework adapters.

    Adapters must not be imported by the AgentReplay core package root. They may
    perform lazy imports of optional dependencies and should fail with a clear
    install hint when those packages are missing.
    """

    info: AdapterInfo

    def instrument(self, target: Any, /, *args: Any, **kwargs: Any) -> Any:
        """Wrap or patch ``target`` so calls are recorded / replayed."""
        ...
