"""Configuration helpers for AgentReplay.

Typed, pydantic-free settings loaded from defaults or ``AGENTREPLAY_*``
environment variables. Configuration never performs network I/O and must not
hold or log secrets.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Final

from agentreplay.exceptions import ConfigError

if TYPE_CHECKING:
    from agentreplay.security.redaction import RedactionPolicy

__all__ = [
    "DEFAULT_LOG_LEVEL",
    "DEFAULT_SQLITE_FILENAME",
    "DEFAULT_STORAGE_DIRNAME",
    "ENV_ALLOW_LIVE_REPLAY",
    "ENV_LOG_LEVEL",
    "ENV_PREFIX",
    "ENV_REDACTION_ENABLED",
    "ENV_REDACTION_EXTRA_FIELDS",
    "ENV_SQLITE_PATH",
    "ENV_STORAGE_DIR",
    "AgentReplayConfig",
    "ConfigError",
]

ENV_PREFIX: Final[str] = "AGENTREPLAY_"

ENV_STORAGE_DIR: Final[str] = f"{ENV_PREFIX}STORAGE_DIR"
ENV_SQLITE_PATH: Final[str] = f"{ENV_PREFIX}SQLITE_PATH"
ENV_REDACTION_ENABLED: Final[str] = f"{ENV_PREFIX}REDACTION_ENABLED"
ENV_ALLOW_LIVE_REPLAY: Final[str] = f"{ENV_PREFIX}ALLOW_LIVE_REPLAY"
ENV_LOG_LEVEL: Final[str] = f"{ENV_PREFIX}LOG_LEVEL"
ENV_REDACTION_EXTRA_FIELDS: Final[str] = f"{ENV_PREFIX}REDACTION_EXTRA_FIELDS"

DEFAULT_STORAGE_DIRNAME: Final[str] = ".agentreplay"
DEFAULT_SQLITE_FILENAME: Final[str] = "agentreplay.db"
DEFAULT_LOG_LEVEL: Final[str] = "WARNING"

_VALID_LOG_LEVELS: Final[frozenset[str]] = frozenset(
    {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "NOTSET"}
)

_TRUE_VALUES: Final[frozenset[str]] = frozenset({"1", "true", "yes", "on"})
_FALSE_VALUES: Final[frozenset[str]] = frozenset({"0", "false", "no", "off"})


def _parse_bool(raw: str, *, key: str) -> bool:
    normalized = raw.strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False
    raise ConfigError(
        f"Invalid boolean for {key}: {raw!r}. "
        f"Expected one of {sorted(_TRUE_VALUES | _FALSE_VALUES)}."
    )


def _parse_path(raw: str, *, key: str) -> Path:
    value = raw.strip()
    if not value:
        raise ConfigError(f"{key} must not be empty.")
    if "\x00" in value:
        raise ConfigError(f"{key} contains an illegal null character.")
    return Path(value)


def _normalize_log_level(raw: str) -> str:
    level = raw.strip().upper()
    if level not in _VALID_LOG_LEVELS:
        raise ConfigError(
            f"Invalid log level: {raw!r}. Expected one of {sorted(_VALID_LOG_LEVELS)}."
        )
    return level


@dataclass(frozen=True, slots=True)
class AgentReplayConfig:
    """Local-first AgentReplay settings.

    Defaults favor safety: redaction enabled, replay offline
    (``allow_live_replay=False``), and storage under ``.agentreplay/``.
    """

    storage_dir: Path = field(default_factory=lambda: Path(DEFAULT_STORAGE_DIRNAME))
    sqlite_path: Path | None = None
    redaction_enabled: bool = True
    redaction_extra_fields: tuple[str, ...] = ()
    allow_live_replay: bool = False
    log_level: str = DEFAULT_LOG_LEVEL

    def __post_init__(self) -> None:
        object.__setattr__(self, "storage_dir", Path(self.storage_dir))
        if self.sqlite_path is not None:
            object.__setattr__(self, "sqlite_path", Path(self.sqlite_path))
        object.__setattr__(self, "log_level", _normalize_log_level(self.log_level))
        object.__setattr__(
            self,
            "redaction_extra_fields",
            tuple(
                str(item).strip()
                for item in self.redaction_extra_fields
                if str(item).strip()
            ),
        )
        self.validate()

    @classmethod
    def defaults(cls) -> AgentReplayConfig:
        """Return a config instance with safe built-in defaults."""
        return cls()

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
        *,
        base: AgentReplayConfig | None = None,
    ) -> AgentReplayConfig:
        """Build config from ``AGENTREPLAY_*`` environment variables.

        Parameters
        ----------
        environ:
            Mapping to read (defaults to ``os.environ``). Injected in tests;
            never requires network access.
        base:
            Optional base config to overlay. Defaults to :meth:`defaults`.
        """
        env = os.environ if environ is None else environ
        current = base if base is not None else cls.defaults()

        storage_dir = current.storage_dir
        sqlite_path = current.sqlite_path
        redaction_enabled = current.redaction_enabled
        redaction_extra_fields = current.redaction_extra_fields
        allow_live_replay = current.allow_live_replay
        log_level = current.log_level
        changed = False

        if ENV_STORAGE_DIR in env:
            storage_dir = _parse_path(env[ENV_STORAGE_DIR], key=ENV_STORAGE_DIR)
            changed = True
        if ENV_SQLITE_PATH in env:
            sqlite_path = _parse_path(env[ENV_SQLITE_PATH], key=ENV_SQLITE_PATH)
            changed = True
        if ENV_REDACTION_ENABLED in env:
            redaction_enabled = _parse_bool(
                env[ENV_REDACTION_ENABLED], key=ENV_REDACTION_ENABLED
            )
            changed = True
        if ENV_REDACTION_EXTRA_FIELDS in env:
            raw_fields = env[ENV_REDACTION_EXTRA_FIELDS]
            redaction_extra_fields = tuple(
                part.strip() for part in raw_fields.split(",") if part.strip()
            )
            changed = True
        if ENV_ALLOW_LIVE_REPLAY in env:
            allow_live_replay = _parse_bool(
                env[ENV_ALLOW_LIVE_REPLAY], key=ENV_ALLOW_LIVE_REPLAY
            )
            changed = True
        if ENV_LOG_LEVEL in env:
            log_level = _normalize_log_level(env[ENV_LOG_LEVEL])
            changed = True

        if not changed:
            return current
        return replace(
            current,
            storage_dir=storage_dir,
            sqlite_path=sqlite_path,
            redaction_enabled=redaction_enabled,
            redaction_extra_fields=redaction_extra_fields,
            allow_live_replay=allow_live_replay,
            log_level=log_level,
        )

    def validate(self) -> None:
        """Validate invariants. Raises :class:`ConfigError` on failure."""
        storage = Path(self.storage_dir)
        if str(storage).strip() == "" or storage == Path(""):
            raise ConfigError("storage_dir must not be empty.")

        if self.sqlite_path is not None:
            sqlite = Path(self.sqlite_path)
            if str(sqlite).strip() == "" or sqlite == Path(""):
                raise ConfigError("sqlite_path must not be empty when set.")

        _normalize_log_level(self.log_level)

        if not isinstance(self.allow_live_replay, bool):
            raise ConfigError("allow_live_replay must be a boolean.")
        if not isinstance(self.redaction_enabled, bool):
            raise ConfigError("redaction_enabled must be a boolean.")

    @property
    def resolved_storage_dir(self) -> Path:
        """Absolute storage directory resolved against the current working directory."""
        return self.storage_dir.expanduser().resolve()

    @property
    def resolved_sqlite_path(self) -> Path:
        """Absolute SQLite database path (default: ``<storage_dir>/agentreplay.db``)."""
        if self.sqlite_path is not None:
            return self.sqlite_path.expanduser().resolve()
        return (self.resolved_storage_dir / DEFAULT_SQLITE_FILENAME).resolve()

    def safe_dict(self) -> dict[str, object]:
        """Return a secrets-free dict suitable for logging or debugging.

        This config intentionally does not store credentials. The method exists
        so callers have a single safe serialization path for diagnostics.
        """
        return {
            "storage_dir": str(self.storage_dir),
            "sqlite_path": str(self.sqlite_path) if self.sqlite_path else None,
            "resolved_storage_dir": str(self.resolved_storage_dir),
            "resolved_sqlite_path": str(self.resolved_sqlite_path),
            "redaction_enabled": self.redaction_enabled,
            "redaction_extra_fields": list(self.redaction_extra_fields),
            "allow_live_replay": self.allow_live_replay,
            "log_level": self.log_level,
        }

    def build_redaction_policy(self) -> RedactionPolicy:
        """Build a :class:`~agentreplay.security.redaction.RedactionPolicy`."""
        from agentreplay.security.redaction import RedactionPolicy, default_policy

        policy = default_policy().merge(
            extra_fields=self.redaction_extra_fields,
            enabled=self.redaction_enabled,
        )
        assert isinstance(policy, RedactionPolicy)
        return policy
