"""Custom agent example using instrument + wrap_tool (AR-151)."""

from __future__ import annotations

from pathlib import Path

from agentreplay import (
    AgentReplay,
    AgentReplayConfig,
    instrument,
    record_llm_call,
    wrap_tool,
)


def build_tools() -> tuple[object, object]:
    def search(query: str) -> list[str]:
        return [f"doc:{query}", f"note:{query}"]

    def summarize(texts: list[str]) -> str:
        return "; ".join(texts)

    return wrap_tool(search, name="search"), wrap_tool(summarize, name="summarize")


@instrument(name="agent.run", kind="chain")
def run_agent(question: str) -> str:
    search, summarize = build_tools()
    hits = search(query=question)
    digest = summarize(texts=hits)
    # Vendor-agnostic LLM stub — no SDK required.
    answer = record_llm_call(
        name="answer",
        model="local-stub",
        request={"question": question, "context": digest},
        response={"content": f"Answer based on: {digest}"},
        usage={"prompt_tokens": 10, "completion_tokens": 8},
    )
    return str(answer["content"])


def main() -> None:
    root = Path(__file__).resolve().parent / ".agentreplay-example"
    root.mkdir(exist_ok=True)
    db = root / "agent.db"
    client = AgentReplay(
        config=AgentReplayConfig(storage_dir=root, sqlite_path=db),
        storage_backend="sqlite",
    )
    with client.trace("custom-agent") as trace:
        output = run_agent("AgentReplay")
        print(output)
    print("saved trace:", trace.id)
    print(f"agentreplay inspect {trace.id} --db {db}")


if __name__ == "__main__":
    main()
