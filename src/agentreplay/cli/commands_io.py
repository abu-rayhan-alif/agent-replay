"""CLI export/import for portable JSON traces (AR-055)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Annotated

import typer

from agentreplay.cli.storage_opts import (
    DbOption,
    PathOption,
    VerboseOption,
    resolve_storage,
)
from agentreplay.config import AgentReplayConfig
from agentreplay.exceptions import AgentReplayError, StorageError
from agentreplay.logging_utils import apply_config
from agentreplay.security.redaction import RedactionPolicy, redact
from agentreplay.storage.serialize import dumps_trace, loads_trace, trace_to_jsonable

# Pickle protocol magic prefixes (never accepted).
_PICKLE_PREFIXES = (b"\x80\x02", b"\x80\x03", b"\x80\x04", b"\x80\x05", b"c__builtin__")


def export_trace(
    trace_id: Annotated[str, typer.Argument(help="Trace id to export")],
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Destination JSON file path",
            dir_okay=False,
            writable=True,
            resolve_path=True,
        ),
    ],
    db: DbOption = None,
    path: PathOption = None,
    redact_payload: Annotated[
        bool,
        typer.Option(
            "--redact/--no-redact",
            help="Apply redaction policy before writing (default: redact).",
        ),
    ] = True,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            help="Overwrite an existing output file.",
        ),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Export a stored trace to a portable schema-versioned JSON file."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)

    try:
        trace = storage.load_trace(trace_id)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if output.exists() and not force:
        typer.secho(
            f"Refusing to overwrite existing file: {output}. Pass --force.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)

    try:
        if redact_payload:
            policy = _policy_from_config(config)
            payload = redact(trace_to_jsonable(trace), policy)
            if not isinstance(payload, dict):
                raise StorageError("Redaction produced a non-object payload.")
            interactions = payload.get("interactions", [])
            if isinstance(interactions, list):
                for item in interactions:
                    if isinstance(item, dict):
                        item["redacted"] = True
            text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
        else:
            text = dumps_trace(trace)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text + "\n", encoding="utf-8")
    except (OSError, StorageError, AgentReplayError, TypeError, ValueError) as exc:
        typer.secho(f"Export failed: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"Exported {trace.id} -> {output}")


def import_trace(
    input_path: Annotated[
        Path,
        typer.Argument(
            help="JSON file produced by export (or a fixture)",
            exists=True,
            dir_okay=False,
            readable=True,
            resolve_path=True,
        ),
    ],
    db: DbOption = None,
    path: PathOption = None,
    redact_payload: Annotated[
        bool,
        typer.Option(
            "--redact/--no-redact",
            help="Re-apply redaction before saving (default: redact).",
        ),
    ] = True,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            help="Overwrite an existing stored trace with the same id.",
        ),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Import a schema-versioned JSON trace into local storage."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)

    try:
        raw = input_path.read_bytes()
    except OSError as exc:
        typer.secho(
            f"Failed to read {input_path}: {exc}", fg=typer.colors.RED, err=True
        )
        raise typer.Exit(code=1) from exc

    if any(raw.startswith(prefix) for prefix in _PICKLE_PREFIXES):
        typer.secho(
            "Refusing to import pickle data. Use schema-versioned JSON only.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)

    try:
        text = raw.decode("utf-8")
        trace = loads_trace(text)
    except UnicodeDecodeError as exc:
        typer.secho(
            f"Import file is not UTF-8 JSON: {exc}",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1) from exc
    except (StorageError, AgentReplayError) as exc:
        typer.secho(f"Invalid trace file: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if not force:
        try:
            storage.load_trace(trace.id)
        except StorageError:
            pass
        else:
            typer.secho(
                f"Trace {trace.id} already exists. Pass --force to overwrite.",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(code=1)

    try:
        if not trace.finalized:
            raise StorageError("Only finalized traces can be imported.")
        if redact_payload:
            policy = _policy_from_config(config)
            payload = redact(trace_to_jsonable(trace), policy)
            if not isinstance(payload, dict):
                raise StorageError("Redaction produced a non-object payload.")
            interactions = payload.get("interactions", [])
            if isinstance(interactions, list):
                for item in interactions:
                    if isinstance(item, dict):
                        item["redacted"] = True
            trace = loads_trace(payload)
        storage.save_trace(trace)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(f"Import failed: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"Imported {trace.id} from {input_path}")


def _policy_from_config(config: AgentReplayConfig) -> RedactionPolicy:
    policy = config.build_redaction_policy()
    if not isinstance(policy, RedactionPolicy):
        return RedactionPolicy(enabled=True)
    if not config.redaction_enabled:
        # CLI default still redacts unless --no-redact; honor config enablement
        # only when the policy already disabled.
        return policy
    return policy
