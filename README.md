# AgentReplay

```text
   ___                    __  ___          __
  / _ | ___ ____ ___  ___/ / / _ \___ ___ / /__ ___ __
 / __ |/ _ `/ -_) _ \/ _  / / , _/ -_) _ \/ / _ `/ // /
/_/ |_|\_, /\__/_//_/\_,_/ /_/|_|\__/ .__/_/\_,_/\_, /
      /___/                        /_/          /___/
```

**Record. Replay. Debug. Test your AI agents.**

[![CI](https://img.shields.io/badge/CI-pending-lightgrey)](https://github.com/abu-rayhan-alif/agent-replay/actions)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-early%20development-orange)](CHANGELOG.md)
[![PyPI](https://img.shields.io/badge/PyPI-not%20published%20yet-lightgrey)](https://pypi.org/project/agentreplay/)
[![GitHub](https://img.shields.io/badge/github-abu--rayhan--alif%2Fagent--replay-blue?logo=github)](https://github.com/abu-rayhan-alif/agent-replay)

---

## What is AgentReplay?

AgentReplay is an open-source, **Python-first** toolkit for recording AI agent
executions, inspecting traces, replaying recorded external interactions,
debugging failures, and (planned) regression evaluation.

It targets a **local-first**, framework-independent core so you can instrument
agents without locking into a single orchestration library.

## Project status

**Early development** — recording, local storage, redaction, offline replay,
instrumentation, diff/debug/eval, pytest regression, CLI export/import, and an
experimental OpenAI and LangChain adapters are implemented. A dashboard remains planned.

### Implemented today

- `AgentReplay` client with SQLite / filesystem / memory storage
- Spans, interactions, write-path redaction
- `wrap_tool`, `instrument`, `record_llm_call`
- Offline `ReplaySession` (fail-closed; no silent live fallback)
- Diff/debug/eval helpers and CLI (`diff`, `debug`, `eval`, `export`, `import`)
- Pytest plugin, golden fixtures, `run_regression_suite`
- Optional adapters: `pip install 'agentreplay[openai]'` / `'agentreplay[langchain]'`
- Examples under `examples/` (recording, regression, OpenAI, LangChain)

### Planned

- Deeper framework coverage
- Web dashboard

## Installation

Requires **Python 3.11+**.

```bash
pip install -e .
pip install -e ".[dev]"      # contributors
pip install -e ".[openai]"   # optional OpenAI adapter
```

## Quick start

```python
from agentreplay import AgentReplay, wrap_tool

def lookup(item: str) -> dict:
    return {"item": item, "ok": True}

tool = wrap_tool(lookup, name="lookup")
client = AgentReplay()

with client.trace("demo") as trace:
    print(tool(item="notebook"))
print(trace.id)
```

```bash
agentreplay list
agentreplay inspect <trace-id>
agentreplay replay <trace-id>
```

More detail: [docs/quickstart.md](docs/quickstart.md).

## Examples

- [examples/basic_recording](examples/basic_recording/)
- [examples/custom_agent](examples/custom_agent/)

## Security defaults

- JSON serialization only (no pickle for traces)
- Redaction enabled on persist
- Replay offline by default (`allow_live=False`)

See [SECURITY.md](SECURITY.md) and [docs/security.md](docs/security.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Local quality gates:

```bash
ruff check src tests
ruff format --check src tests
mypy src tests
python -m coverage run -m pytest
python -m coverage report --fail-under=70
```

## License

MIT — see [LICENSE](LICENSE).
