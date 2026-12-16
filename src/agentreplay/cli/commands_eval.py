"""CLI eval command (AR-054)."""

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
from agentreplay.evaluation import (
    Evaluator,
    InteractionCount,
    SpanExists,
    TraceSucceeded,
    export_report_json,
    get_evaluator,
    list_evaluators,
    run_evaluators,
)
from agentreplay.exceptions import AgentReplayError, EvaluationError, StorageError
from agentreplay.logging_utils import apply_config


def eval_command(
    trace_id: Annotated[str, typer.Argument(help="Trace id to evaluate")],
    db: DbOption = None,
    path: PathOption = None,
    evaluators: Annotated[
        list[str] | None,
        typer.Option(
            "--evaluator",
            "-e",
            help=(
                "Evaluator name: trace_succeeded, span_exists:NAME, "
                "interaction_count, or a registered custom name. "
                "Repeatable. Default: trace_succeeded."
            ),
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", help="Write JSON report to this path"),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print JSON report to stdout"),
    ] = False,
    verbose: VerboseOption = False,
) -> None:
    """Run deterministic evaluators against a stored trace (offline)."""
    storage, config = resolve_storage(db=db, path=path)
    apply_config(replace(config, log_level="INFO") if verbose else config)
    try:
        trace = storage.load_trace(trace_id)
    except (StorageError, AgentReplayError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    try:
        selected = _resolve_evaluators(evaluators)
        report = run_evaluators(trace, selected)
    except EvaluationError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if output is not None:
        export_report_json(report, output)
        typer.echo(f"Wrote {output}")

    if as_json:
        typer.echo(json.dumps(report.to_dict(), indent=2, default=str))
    else:
        typer.echo(f"passed={report.passed} results={len(report.results)}")
        for result in report.results:
            mark = "PASS" if result.passed else "FAIL"
            typer.echo(f"[{mark}] {result.evaluator_name}: {result.message}")
        registered = list_evaluators()
        if registered and verbose:
            typer.echo(f"Registered custom evaluators: {', '.join(registered)}")

    if not report.passed:
        raise typer.Exit(code=1)


def _resolve_evaluators(names: list[str] | None) -> list[Evaluator]:
    if not names:
        return [TraceSucceeded()]
    resolved: list[Evaluator] = []
    for raw in names:
        text = raw.strip()
        if text == "trace_succeeded":
            resolved.append(TraceSucceeded())
        elif text.startswith("span_exists:"):
            resolved.append(SpanExists(span_name=text.split(":", 1)[1]))
        elif text == "interaction_count":
            resolved.append(InteractionCount(min_count=1))
        else:
            resolved.append(get_evaluator(text))
    return resolved
