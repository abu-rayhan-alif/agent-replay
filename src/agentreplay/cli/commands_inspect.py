"""CLI list and inspect commands (AR-051)."""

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
from agentreplay.core.span import Span
from agentreplay.core.types import Status
from agentreplay.exceptions import AgentReplayError, StorageError
from agentreplay.logging_utils import apply_config
from agentreplay.storage.base import ListFilter


def list_traces(
    db: DbOption = None,
    path: PathOption = None,
    status: Annotated[
        str | None,
        typer.Option("--status", help="Filter by status: unset|ok|error"),
    ] = None,
    name_prefix: Annotated[
        str | None,
        typer.Option("--name-prefix", help="Filter by trace name prefix"),
    ] = None,
    limit: Annotated[
        int | None,
        typer.Option("--limit", min=1, help="Maximum rows to show"),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit JSON instead of a table"),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """List saved traces from local storage."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)
    filters = ListFilter(status=status, name_prefix=name_prefix, limit=limit)
    try:
        rows = storage.list_traces(filters)
    except StorageError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        payload = [
            {
                "id": row.id,
                "name": row.name,
                "status": str(row.status),
                "started_at": row.started_at.isoformat(),
                "ended_at": None if row.ended_at is None else row.ended_at.isoformat(),
                "schema_version": row.schema_version,
            }
            for row in rows
        ]
        typer.echo(json.dumps(payload, indent=2))
        return

    if not rows:
        typer.echo("No traces found.")
        return

    typer.echo(f"{'ID':<36}  {'STATUS':<6}  {'NAME':<24}  STARTED")
    for row in rows:
        typer.echo(
            f"{row.id:<36}  {row.status!s:<6}  {row.name[:24]:<24}  "
            f"{row.started_at.isoformat()}"
        )


def inspect_trace(
    trace_id: Annotated[str, typer.Argument(help="Trace id to inspect")],
    db: DbOption = None,
    path: PathOption = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit full JSON payload"),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Show spans and interactions for a stored trace."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)

    try:
        trace = storage.load_trace(trace_id)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(json.dumps(trace.to_dict(), indent=2, default=str))
        return

    typer.echo(f"Trace: {trace.name} ({trace.id})")
    typer.echo(f"Status: {trace.status}")
    typer.echo(f"Started: {trace.started_at.isoformat()}")
    if trace.ended_at is not None:
        typer.echo(f"Ended:   {trace.ended_at.isoformat()}")
    typer.echo(f"Spans: {len(trace.spans)}  Interactions: {len(trace.interactions)}")
    typer.echo("")
    typer.echo("Spans:")

    by_parent: dict[str | None, list[Span]] = {}
    for span in trace.spans:
        by_parent.setdefault(span.parent_span_id, []).append(span)

    def _walk(parent_id: str | None, indent: int) -> None:
        for span in by_parent.get(parent_id, []):
            marker = "!" if span.status == Status.ERROR else "-"
            typer.echo(
                f"{'  ' * indent}{marker} {span.name} [{span.kind}] "
                f"status={span.status} id={span.id}"
            )
            _walk(span.id, indent + 1)

    _walk(None, 0)

    if trace.interactions:
        typer.echo("")
        typer.echo("Interactions:")
        for item in trace.interactions:
            key = item.match_key
            shown = key if len(key) <= 64 else f"{key[:61]}..."
            typer.echo(f"- {item.kind}:{item.name} key={shown}")
