# Example: OpenAI adapter (optional)

Shows how to instrument an OpenAI-compatible client with AgentReplay.

This example uses a **local fake client** so it runs offline with no API key and
no network. Swap the fake for a real `openai.OpenAI()` client after installing
the optional extra.

## Install

```bash
pip install -e .
# Optional — only needed for the real OpenAI SDK:
pip install -e ".[openai]"
```

## Run

```bash
python examples/openai_adapter/main.py
```

## Notes

- Core `agentreplay` does not depend on `openai`.
- Recording uses `record_llm_call`; replay serves the stored response offline.
- Persist with redaction enabled before sharing traces.
