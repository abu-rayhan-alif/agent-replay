# Example: Custom agent with tools

Framework-independent mini-agent using `@instrument`, `wrap_tool`, and
`record_llm_call`. Runs fully offline with fake tools and a stub LLM response.

## Run

```bash
pip install -e .
python examples/custom_agent/main.py
```

Inspect:

```bash
agentreplay list --db examples/custom_agent/.agentreplay-example/agent.db
agentreplay inspect <trace-id> --db examples/custom_agent/.agentreplay-example/agent.db
```

## Notes

- No live network or provider SDKs
- Demonstrates recording of tool + LLM interactions for later offline replay
