"""Basic recording example (AR-150) — no live API keys required."""

from __future__ import annotations

from pathlib import Path

from agentreplay import AgentReplay, AgentReplayConfig, wrap_tool


def main() -> None:
    root = Path(__file__).resolve().parent / ".agentreplay-example"
    root.mkdir(exist_ok=True)
    db = root / "example.db"

    def lookup(item: str) -> dict[str, str]:
        return {"item": item, "status": "ok"}

    tool = wrap_tool(lookup, name="lookup")
    client = AgentReplay(
        config=AgentReplayConfig(storage_dir=root, sqlite_path=db),
        storage_backend="sqlite",
    )

    with client.trace("basic-recording") as trace:
        with client.span("step-1"):
            result = tool(item="notebook")
            print("tool result:", result)

    print("saved trace:", trace.id)
    print("inspect with:")
    print(f"  agentreplay inspect {trace.id} --db {db}")
    print("list with:")
    print(f"  agentreplay list --db {db}")


if __name__ == "__main__":
    main()
