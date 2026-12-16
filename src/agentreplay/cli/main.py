"""Typer CLI entrypoint for AgentReplay."""

from __future__ import annotations

import typer

from agentreplay import __version__
from agentreplay.cli.commands_debug import debug_command, diff_command
from agentreplay.cli.commands_eval import eval_command
from agentreplay.cli.commands_inspect import inspect_trace, list_traces
from agentreplay.cli.commands_io import export_trace, import_trace
from agentreplay.cli.commands_replay import replay_trace

app = typer.Typer(
    name="agentreplay",
    help="Record. Replay. Debug. Test your AI agents.",
    add_completion=False,
    no_args_is_help=True,
)


@app.callback()  # type: ignore[misc]
def _root() -> None:
    """Record. Replay. Debug. Test your AI agents."""


@app.command("version")  # type: ignore[misc]
def version() -> None:
    """Print the installed AgentReplay version."""
    typer.echo(__version__)


app.command("list")(list_traces)
app.command("inspect")(inspect_trace)
app.command("replay")(replay_trace)
app.command("diff")(diff_command)
app.command("debug")(debug_command)
app.command("eval")(eval_command)
app.command("export")(export_trace)
app.command("import")(import_trace)


def main() -> None:
    """Run the CLI application."""
    app()


if __name__ == "__main__":
    main()
