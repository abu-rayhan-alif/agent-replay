# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

See [docs/versioning.md](docs/versioning.md) for the release process.

## [Unreleased]

### Added

- Recording SDK: traces, spans, interactions, `AgentReplay` client, SQLite/filesystem/memory storage
- Redaction on write path with configurable policy
- Offline `ReplaySession` with match-key catalog, mocking via `wrap_tool` / `record_llm_call`, network guard
- Instrumentation: `instrument`, `wrap_tool`, `record_llm_call`
- CLI: `agentreplay list|inspect|replay|diff|debug|eval|version`
- Debugging: span tree/summary, execution match, payload-free diff, failure reports
- Evaluation: models, runner, built-ins, registry, JSON export
- Regression testing: golden JSON fixtures, assertions, `run_regression_suite`
- Pytest plugin (`pytest11`): fixtures, `@pytest.mark.agentreplay`, `--agentreplay-update-goldens`
- CLI: `export` / `import` for portable JSON traces (redact-by-default; no silent overwrite; no pickle)
- Optional OpenAI adapter (`agentreplay[openai]`) under `agentreplay.integrations`
- Optional LangChain callback adapter (`agentreplay[langchain]`) — experimental
- Large-trace reliability tests; concurrency isolation tests; storage benchmarks script
- CI: packaging job, optional-extras smoke, publish dry-run via `workflow_dispatch`
- Security regressions for pickle ban and offline defaults
- Examples: `basic_recording`, `custom_agent`, `replay_regression`, `openai_adapter`, `langchain_adapter`
- Docs: API, CLI, workflow, integrations, publishing, plus refreshed architecture/FAQ/contributing

### Fixed

- Persist traces on failure after the recorder context finalizes (`AgentReplay.trace`)

### Security

- Trace persistence uses JSON only (no pickle)
- Replay offline-by-default; `allow_live` requires explicit opt-in and warns

## [0.1.0] - TBD

First public recording MVP (tag/publish pending explicit approval).

[Unreleased]: https://github.com/abu-rayhan-alif/agent-replay/compare/HEAD...HEAD
[0.1.0]: https://github.com/abu-rayhan-alif/agent-replay/releases/tag/v0.1.0
