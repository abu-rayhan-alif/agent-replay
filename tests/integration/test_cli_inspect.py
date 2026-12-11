"""CLI list/inspect/replay integration tests (AR-050-052)."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from agentreplay import AgentReplay, AgentReplayConfig, wrap_tool
from agentreplay.cli.main import app

runner = CliRunner()


def test_cli_help_lists_mvp_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "list" in result.stdout
    assert "inspect" in result.stdout
    assert "replay" in result.stdout
    assert "version" in result.stdout


def test_cli_bad_command_nonzero() -> None:
    result = runner.invoke(app, ["not-a-real-command"])
    assert result.exit_code != 0


def test_list_inspect_replay_round_trip(tmp_path: Path) -> None:
    db = tmp_path / "cli.db"

    def echo(text: str) -> str:
        return text.upper()

    tool = wrap_tool(echo, name="echo")
    client = AgentReplay(
        config=AgentReplayConfig(storage_dir=tmp_path, sqlite_path=db),
        storage_backend="sqlite",
    )
    with client.trace("cli-demo") as trace:
        assert tool(text="hi") == "HI"

    listed = runner.invoke(app, ["list", "--db", str(db)])
    assert listed.exit_code == 0
    assert trace.id in listed.stdout
    assert "cli-demo" in listed.stdout

    inspected = runner.invoke(app, ["inspect", trace.id, "--db", str(db)])
    assert inspected.exit_code == 0
    assert "Spans:" in inspected.stdout
    assert "Interactions:" in inspected.stdout

    missing = runner.invoke(app, ["inspect", "missing-id", "--db", str(db)])
    assert missing.exit_code != 0

    replayed = runner.invoke(app, ["replay", trace.id, "--db", str(db)])
    assert replayed.exit_code == 0
    assert "offline" in replayed.stdout.lower()
    assert "allow_live: False" in replayed.stdout
