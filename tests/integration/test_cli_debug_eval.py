"""CLI diff/debug/eval integration tests (AR-053, AR-054)."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from agentreplay import AgentReplay, AgentReplayConfig
from agentreplay.cli.main import app

runner = CliRunner()


def test_cli_diff_debug_eval(tmp_path: Path) -> None:
    db = tmp_path / "dbg.db"
    client = AgentReplay(
        config=AgentReplayConfig(storage_dir=tmp_path, sqlite_path=db),
        storage_backend="sqlite",
    )
    with client.trace("baseline") as left:
        with client.span("step", attributes={"env": "test"}):
            client.recorder.record_interaction(
                "tool",
                kind="tool",
                request={"q": 1},
                response="ok",
            )

    try:
        with client.trace("candidate") as right:
            with client.span("step", attributes={"env": "prod"}):
                client.recorder.record_interaction(
                    "tool",
                    kind="tool",
                    request={"q": 2},
                    response="ok",
                )
                raise RuntimeError("bad")
    except RuntimeError:
        pass

    diffed = runner.invoke(app, ["diff", left.id, right.id, "--db", str(db)])
    assert diffed.exit_code != 0
    assert "->" in diffed.stdout or "change" in diffed.stdout.lower()

    debugged = runner.invoke(app, ["debug", right.id, "--db", str(db)])
    assert debugged.exit_code != 0
    assert "Error" in debugged.stdout or "failure" in debugged.stdout.lower()

    evaluated = runner.invoke(
        app,
        ["eval", left.id, "--db", str(db), "-e", "trace_succeeded", "--json"],
    )
    assert evaluated.exit_code == 0
    assert '"passed": true' in evaluated.stdout
