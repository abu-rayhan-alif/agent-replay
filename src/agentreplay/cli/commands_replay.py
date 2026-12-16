"""CLI replay command (AR-052)."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Annotated

import typer

from agentreplay.cli.storage_opts import (
    DbOption,
    PathOption,
    VerboseOption,
    resolve_storage,
)
from agentreplay.exceptions import AgentReplayError, StorageError
from agentreplay.logging_utils import apply_config
from agentreplay.replay import ReplaySession


def replay_trace(
    trace_id: Annotated[str, typer.Argument(help="Trace id to load for replay")],
    db: DbOption = None,
    path: PathOption = None,
    allow_live: Annotated[
        bool,
        typer.Option(
            "--allow-live",
            help="DANGEROUS: permit live network during replay (default: offline).",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit JSON summary"),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Load a recorded trace into an offline ReplaySession and print a summary.

    Default mode keeps ``allow_live=False`` (network guard on). Full agent
    re-execution with mocked tools is done in Python via ``ReplaySession``.
    """
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)

    try:
        session = ReplaySession.from_storage(storage, trace_id, allow_live=allow_live)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    interaction_count = len(session.catalog)
    with session:
        result = session.finish()

    summary = {
        "trace_id": trace_id,
        "allow_live": allow_live,
        "interactions": interaction_count,
        "success": result.success,
        "matched": result.matched,
        "missing": result.missing,
        "extra": interaction_count,
        "message": (
            "Replay catalog loaded offline."
            if not allow_live
            else "Replay catalog loaded with allow_live=True (dangerous)."
        ),
    }

    if as_json:
        payload = result.to_dict()
        payload.update(summary)
        typer.echo(json.dumps(payload, indent=2))
    else:
        typer.echo(summary["message"])
        typer.echo(f"Trace: {trace_id}")
        typer.echo(f"Recorded interactions: {interaction_count}")
        typer.echo(f"allow_live: {allow_live}")

    if allow_live:
        typer.secho(
            "Warning: --allow-live disables the offline network guard.",
            fg=typer.colors.YELLOW,
            err=True,
        )
