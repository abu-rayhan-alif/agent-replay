"""Pytest plugin fixtures for AgentReplay (AR-092)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from agentreplay.config import AgentReplayConfig
from agentreplay.core.trace import Trace
from agentreplay.storage.memory import InMemoryStorage
from agentreplay.testing.fixtures import (
    DEFAULT_FIXTURE_DIRNAME,
    load_trace_fixture,
    save_trace_fixture,
)

__all__ = [
    "agentreplay_config",
    "agentreplay_fixture_root",
    "agentreplay_storage",
    "agentreplay_update_goldens",
    "load_agentreplay_fixture",
    "pytest_addoption",
    "pytest_configure",
]


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register AgentReplay CLI options (golden updates are explicit only)."""
    group = parser.getgroup("agentreplay")
    group.addoption(
        "--agentreplay-update-goldens",
        action="store_true",
        default=False,
        help=(
            "Allow rewriting golden trace fixtures via save helpers. "
            "Never enable in CI."
        ),
    )
    group.addoption(
        "--agentreplay-fixtures",
        action="store",
        default=None,
        help="Directory containing AgentReplay JSON golden fixtures.",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register the agentreplay marker."""
    config.addinivalue_line(
        "markers",
        "agentreplay: mark a test as an AgentReplay regression test",
    )


@pytest.fixture  # type: ignore[misc]
def agentreplay_update_goldens(pytestconfig: pytest.Config) -> bool:
    """True only when ``--agentreplay-update-goldens`` was passed."""
    return bool(pytestconfig.getoption("--agentreplay-update-goldens"))


@pytest.fixture  # type: ignore[misc]
def agentreplay_fixture_root(
    pytestconfig: pytest.Config, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """Fixture directory: CLI override, else ``tests/fixtures`` if present."""
    configured = pytestconfig.getoption("--agentreplay-fixtures")
    if configured:
        return Path(configured).expanduser().resolve()
    candidate = Path.cwd() / "tests" / DEFAULT_FIXTURE_DIRNAME
    if candidate.is_dir():
        return candidate.resolve()
    # Isolated empty root for packages that have not checked in fixtures yet.
    return Path(tmp_path_factory.mktemp("agentreplay-fixtures"))


@pytest.fixture  # type: ignore[misc]
def agentreplay_config(tmp_path: Path) -> AgentReplayConfig:
    """Isolated local-first config with redaction on and live replay off."""
    return AgentReplayConfig(
        storage_dir=tmp_path / ".agentreplay",
        sqlite_path=tmp_path / ".agentreplay" / "test.db",
        redaction_enabled=True,
        allow_live_replay=False,
        log_level="WARNING",
    )


@pytest.fixture  # type: ignore[misc]
def agentreplay_storage() -> InMemoryStorage:
    """Ephemeral in-memory storage for unit/regression tests."""
    return InMemoryStorage()


@pytest.fixture  # type: ignore[misc]
def load_agentreplay_fixture(
    agentreplay_fixture_root: Path,
) -> Iterator[Callable[[str], Trace]]:
    """Return a callable ``load(name) -> Trace`` bound to the fixture root."""

    def _load(name: str) -> Trace:
        return load_trace_fixture(name, root=agentreplay_fixture_root)

    yield _load


@pytest.fixture  # type: ignore[misc]
def save_agentreplay_fixture(
    agentreplay_fixture_root: Path,
    agentreplay_update_goldens: bool,
) -> Iterator[Callable[[str, Trace], Path]]:
    """Return ``save(name, trace)`` that requires ``--agentreplay-update-goldens``."""

    def _save(name: str, trace: Trace) -> Path:
        return save_trace_fixture(
            name,
            trace,
            root=agentreplay_fixture_root,
            update=agentreplay_update_goldens,
        )

    yield _save
