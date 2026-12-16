# AgentReplay

**Record. Replay. Debug. Test your AI agents.**

AgentReplay is an open-source, Python-first toolkit for recording AI agent
executions, inspecting traces, replaying recorded external interactions,
evaluating runs, and regression-testing agents offline.

## Project status

**Early development** with a usable local-first recording / replay / test stack.

### Available now

- `AgentReplay` client and local storage (SQLite, filesystem, memory)
- Instrumentation: `instrument`, `wrap_tool`, `record_llm_call`
- Write-path redaction and offline `ReplaySession`
- Diff/debug helpers and evaluation runners
- Pytest plugin, golden fixtures, and `run_regression_suite`
- CLI: `list`, `inspect`, `replay`, `diff`, `debug`, `eval`, `export`, `import`, `version`
- Optional adapters (`openai`, `langchain` extras)
- Packaging / publish dry-run workflows for maintainers
- Examples under `examples/`

### Coming later

- Dashboard
- Live PyPI trusted-publisher configuration + tagged releases

## Next steps

- [Installation](installation.md)
- [Quickstart](quickstart.md)
- [Workflow](workflow.md)
- [CLI](cli.md)
- [API](api.md)
- [Integrations](integrations.md)
- [Security](security.md)
- [Contributing](contributing.md)
