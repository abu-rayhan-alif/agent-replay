"""Shared CLI options for storage backends."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from agentreplay.config import AgentReplayConfig
from agentreplay.storage.base import StorageBackend
from agentreplay.storage.filesystem import FilesystemStorage
from agentreplay.storage.sqlite import SQLiteStorage

DbOption = Annotated[
    Path | None,
    typer.Option(
        "--db",
        help="SQLite database path (overrides AGENTREPLAY_SQLITE_PATH).",
        exists=False,
        dir_okay=False,
        writable=True,
        resolve_path=True,
    ),
]

PathOption = Annotated[
    Path | None,
    typer.Option(
        "--path",
        help="Filesystem storage directory (overrides AGENTREPLAY_STORAGE_DIR).",
        exists=False,
        file_okay=False,
        writable=True,
        resolve_path=True,
    ),
]

VerboseOption = Annotated[
    bool,
    typer.Option("--verbose", "-v", help="Enable verbose (INFO) logging."),
]


def resolve_storage(
    *,
    db: Path | None,
    path: Path | None,
) -> tuple[StorageBackend, AgentReplayConfig]:
    """Build storage from CLI flags and environment/config defaults."""
    config = AgentReplayConfig.from_env()
    if path is not None:
        config = AgentReplayConfig(
            storage_dir=path,
            sqlite_path=db if db is not None else config.sqlite_path,
            redaction_enabled=config.redaction_enabled,
            redaction_extra_fields=config.redaction_extra_fields,
            allow_live_replay=config.allow_live_replay,
            log_level="INFO",
        )
    elif db is not None:
        config = AgentReplayConfig(
            storage_dir=config.storage_dir,
            sqlite_path=db,
            redaction_enabled=config.redaction_enabled,
            redaction_extra_fields=config.redaction_extra_fields,
            allow_live_replay=config.allow_live_replay,
            log_level=config.log_level,
        )

    if path is not None and db is None:
        return FilesystemStorage(config.resolved_storage_dir), config
    return SQLiteStorage(config.resolved_sqlite_path), config
