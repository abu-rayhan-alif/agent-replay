# FAQ

## Is AgentReplay production-ready?

No. It is in early development (pre-alpha). Expect breaking changes before `1.0`.

## Can I record and replay agents today?

Yes — for local Python agents using `AgentReplay`, `wrap_tool`, `record_llm_call`,
and offline `ReplaySession`. Optional OpenAI instrumentation is experimental.
See [Quickstart](quickstart.md) and [Workflow](workflow.md).

## Which Python versions are supported?

Python **3.11+**.

## Which agent frameworks are supported?

The core is framework-independent. Experimental adapters:

- OpenAI: `pip install 'agentreplay[openai]'`
- LangChain callbacks: `pip install 'agentreplay[langchain]'` (minimal LLM
  start/end capture; streaming/complex agents untested)

See [Integrations](integrations.md).

## Where should I report bugs?

Use GitHub Issues with the Bug Report template. For security issues, see
[SECURITY.md](../SECURITY.md).

## Why is the `ticket/` folder missing from Git?

`ticket/` is intentionally gitignored. It is for local planning notes and must
not be committed.

## Will traces be uploaded to a cloud service by default?

No. AgentReplay is **local-first**. Any remote features would be explicit and
optional.

## How do I share a trace safely?

```bash
agentreplay export TRACE_ID -o trace.json   # redacts by default
```

Prefer redaction-on; never commit raw secrets. Use JSON fixtures only (no pickle).

## Can I help implement features?

Yes. See [Contributing](contributing.md) and open an issue before large changes.
