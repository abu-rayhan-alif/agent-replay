"""CLI startup and version command tests."""

from __future__ import annotations

from typer.testing import CliRunner

from agentreplay import __version__
from agentreplay.cli.main import app

runner = CliRunner()


def test_cli_help_exits_zero() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "AgentReplay" in result.stdout or "Record" in result.stdout


def test_cli_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout
