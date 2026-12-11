# Installation

## Requirements

- Python **3.11** or newer
- `pip` (or an equivalent installer)

## Install from source

While AgentReplay is unpublished / pre-alpha:

```bash
git clone https://github.com/abu-rayhan-alif/agent-replay.git
cd agent-replay
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -e .
```

## Development install

```bash
pip install -e ".[dev]"
```

This installs testing, linting, typing, and documentation tools.

## Optional extras

```bash
pip install -e ".[openai]"      # experimental OpenAI adapter
pip install -e ".[langchain]"   # declared for future adapter; not implemented yet
pip install -e ".[docs]"        # MkDocs only
```

Default install stays minimal (`typer` only). See [Integrations](integrations.md).

## Verify

```bash
agentreplay version
python -c "import agentreplay; print(agentreplay.__version__)"
```

## Optional documentation build

```bash
pip install -e ".[docs]"
mkdocs serve
```

## Configuration

Optional environment variables (prefix `AGENTREPLAY_`) control storage paths,
redaction, offline replay, and log level. See [Configuration](configuration.md).

## Notes

- Do not commit virtual environments, `.env` files, or local databases.
- PyPI install instructions will be added when a release is published.
