"""Helpers for optional integration dependencies."""

from __future__ import annotations

from types import ModuleType

__all__ = ["missing_extra_message", "require_module"]


def missing_extra_message(*, extra: str, package: str) -> str:
    return (
        f"The {package!r} package is required for this integration. "
        f"Install it with: pip install 'agentreplay[{extra}]'"
    )


def require_module(name: str, *, extra: str, package: str) -> ModuleType:
    """Import ``name`` or raise ImportError with an install hint."""
    try:
        return __import__(name)
    except ImportError as exc:
        raise ImportError(missing_extra_message(extra=extra, package=package)) from exc
