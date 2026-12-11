# Example: LangChain callback adapter (optional, experimental)

Demonstrates `AgentReplayCallbackHandler` in **record mode** with a local fake
LLM event sequence — no LangChain install and no network required.

## Install

```bash
pip install -e .
# Optional — only needed for real LangChain types:
pip install -e ".[langchain]"
```

## Run

```bash
python examples/langchain_adapter/main.py
```

## Limitations

- Experimental; streaming and complex agents are untested
- Prefer `wrap_tool` / `record_llm_call` for production-critical paths
- See `docs/integrations.md`
