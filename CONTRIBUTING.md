# Contributing to AgentReplay

Thank you for considering a contribution. AgentReplay is early-stage; small,
well-scoped changes are especially welcome.

## Code of Conduct

By participating, you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- Report bugs and propose features via GitHub Issues
- Improve documentation and examples
- Add tests for existing behavior
- Implement roadmap items from Issues labeled `good first issue` or `help wanted`
- Review pull requests

## Development setup

Requirements:

- Python 3.11+
- Git
- Recommended: a virtual environment

```bash
git clone https://github.com/abu-rayhan-alif/agent-replay.git
cd agent-replay
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
pre-commit install
```

## Project layout

- `src/agentreplay/` — library and CLI source
  - `core/`, `storage/`, `replay/`, `instrumentation/`, `debugging/`, `evaluation/`, `testing/`, `security/`, `cli/`
  - `integrations/` — optional adapters (lazy vendor imports; not part of core `__all__`)
- `tests/` — unit and integration tests
- `docs/` — MkDocs documentation (`mkdocs serve` after `pip install -e ".[docs]"`)
- `examples/` — runnable examples (`basic_recording`, `custom_agent`, `replay_regression`, `openai_adapter`)
- `ticket/` — **local-only** planning notes (gitignored; do not commit)

### Optional extras

Keep the default install minimal. Add vendor SDKs only via extras
(`openai`, planned `langchain`). Do not import those packages from core modules.

## Coding standards

- Prefer clear, typed Python over clever abstractions
- Keep runtime dependencies minimal
- Do not invent personal author identity or credentials in docs
- Do not commit secrets, `.env` files, or local databases
- Avoid `pickle` for trace/persistence data
- Public APIs should only be exported when implemented
- Raise typed errors from `agentreplay.exceptions` (see below)

### Public export policy

`agentreplay.__all__` is the supported public surface. Rules:

1. **Export only implemented, stable APIs** — do not add placeholders, planned
   clients, or unfinished record/replay helpers to `__all__`.
2. **Prefer package-root imports for public symbols** — e.g.
   `from agentreplay import AgentReplayConfig, ConfigError`.
3. **Submodules may exist before they are public** — importing
   `agentreplay.core` during development is fine; it is not a stability promise
   until listed in `__all__` and documented.
4. **When finishing a feature ticket**, update `__all__`, docs, and tests in the
   same change that makes the API real.
5. **Exceptions** — library code raises subclasses of `AgentReplayError`
   (`ConfigError`, `StorageError`, `ReplayError`, `EvaluationError`,
   `InstrumentationError`). Do not raise bare `Exception` for expected failures.

### Typed errors

```python
from agentreplay import AgentReplayError, ConfigError

try:
    ...
except ConfigError:
    ...
except AgentReplayError:
    ...
```

### Lint, typecheck, and test

Local commands should match CI:

```bash
ruff check src tests
ruff format --check src tests
mypy src
python -m coverage run -m pytest
python -m coverage report --fail-under=70 --show-missing
python -m build && twine check dist/*
```

Or:

```bash
make check
```

Coverage threshold is **70%** package-wide (`pyproject.toml` / CI).

### Pre-commit (aligned with CI)

```bash
pip install -e ".[dev]"
pre-commit install
pre-commit run --all-files
```

Hooks run Ruff (check+format) and Mypy on `src`, matching the CI quality job.
Optional performance benchmarks are excluded from default pytest
(`-m "not benchmark"`); run them with:

```bash
python scripts/benchmark_storage.py
pytest -m benchmark
```

### Dependabot

Dependabot opens weekly PRs for `pip` and `github-actions` (labels:
`dependencies`). Maintainers should review CI status before merging bumps.

## Pull requests

1. Open an issue first for larger changes.
2. Create a focused branch from `main`.
3. Keep commits readable; prefer small PRs.
4. Add or update tests when behavior changes.
5. Update docs when user-facing behavior changes.
6. Fill out the pull request template.

## Commit messages

Use concise, imperative messages:

- `Add CLI version command`
- `Fix package import path`
- `Document installation steps`

## Security

Do not open public issues for vulnerabilities. See [SECURITY.md](SECURITY.md).

## License

By contributing, you agree that your contributions will be licensed under the
MIT License.
