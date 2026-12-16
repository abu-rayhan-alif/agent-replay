"""CLI diff and debug commands (AR-053)."""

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
from agentreplay.debugging import debug_report, diff_traces
from agentreplay.exceptions import AgentReplayError, StorageError
from agentreplay.logging_utils import apply_config


def diff_command(
    left_id: Annotated[str, typer.Argument(help="Baseline trace id")],
    right_id: Annotated[str, typer.Argument(help="Candidate trace id")],
    db: DbOption = None,
    path: PathOption = None,
    include_volatile: Annotated[
        bool,
        typer.Option(
            "--include-volatile",
            help="Include ids/timestamps in the diff (default: ignore).",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit DiffReport JSON"),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Compare two stored traces (payload-free structural diff)."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)
    try:
        left = storage.load_trace(left_id)
        right = storage.load_trace(right_id)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    report = diff_traces(left, right, include_volatile=include_volatile)
    if as_json:
        typer.echo(json.dumps(report.to_dict(), indent=2, default=str))
    else:
        if report.identical:
            typer.echo("No differences.")
        else:
            typer.echo(f"Found {len(report.changes)} change(s):")
            for change in report.changes:
                typer.echo(
                    f"- [{change.kind}] {change.path}: "
                    f"{change.left!r} -> {change.right!r}"
                )
    if not report.identical:
        raise typer.Exit(code=1)


def debug_command(
    trace_id: Annotated[str, typer.Argument(help="Trace id to debug")],
    db: DbOption = None,
    path: PathOption = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit DebugReport JSON"),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Summarize failure spans and suggested next steps for a trace."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)
    try:
        trace = storage.load_trace(trace_id)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    report = debug_report(trace=trace)
    if as_json:
        typer.echo(json.dumps(report.to_dict(), indent=2, default=str))
    else:
        typer.echo(f"{report.title} (success={report.success})")
        if report.status:
            typer.echo(f"Status: {report.status}")
        for message in report.error_messages:
            typer.echo(f"Error: {message}")
        for path_names in report.error_paths:
            typer.echo(f"Path: {' > '.join(path_names)}")
        typer.echo("Next steps:")
        for step in report.suggested_next_steps:
            typer.echo(f"- {step}")
    if not report.success:
        raise typer.Exit(code=1)
