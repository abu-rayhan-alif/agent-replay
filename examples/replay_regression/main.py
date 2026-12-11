"""Offline replay demo for the regression example (AR-152)."""

from __future__ import annotations

from pathlib import Path

from agentreplay import AgentReplay, AgentReplayConfig, ReplaySession, wrap_tool
from agentreplay.testing import load_trace_fixture, save_trace_fixture

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"


def main() -> None:
    FIXTURES.mkdir(exist_ok=True)
    live = {"n": 0}

    def echo(text: str) -> str:
        live["n"] += 1
        return text.upper()

    tool = wrap_tool(echo, name="echo")
    client = AgentReplay(
        config=AgentReplayConfig(
            storage_dir=ROOT / ".agentreplay-example",
            sqlite_path=ROOT / ".agentreplay-example" / "demo.db",
        ),
        storage_backend="memory",
    )

    with client.trace("replay-regression-demo") as trace:
        with client.span("work"):
            assert tool(text="hi") == "HI"
    assert live["n"] == 1

    golden = FIXTURES / "demo-golden.json"
    if not golden.exists():
        save_trace_fixture("demo-golden", trace, root=FIXTURES, update=True)
        print("wrote", golden)
    else:
        print("golden exists:", golden)

    baseline = load_trace_fixture("demo-golden", root=FIXTURES)
    live["n"] = 0
    with ReplaySession.from_trace(baseline):
        assert tool(text="hi") == "HI"
    assert live["n"] == 0
    print("offline replay ok; live calls during replay:", live["n"])


if __name__ == "__main__":
    main()
