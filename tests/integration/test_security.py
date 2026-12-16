"""Security regression: pickle ban and offline replay defaults (AR-104)."""

from __future__ import annotations

import ast
from pathlib import Path

from agentreplay.config import AgentReplayConfig
from agentreplay.replay import ReplaySession
from agentreplay.storage.serialize import dumps_trace, loads_trace

_SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "agentreplay"
_STORAGE_ROOT = _SRC_ROOT / "storage"
_CORE_ROOT = _SRC_ROOT / "core"


def _python_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.py") if path.is_file())


def _imports_pickle(path: Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "pickle" or alias.name.startswith("pickle."):
                    return True
        if isinstance(node, ast.ImportFrom) and (
            node.module == "pickle"
            or (node.module is not None and node.module.startswith("pickle."))
        ):
            return True
    return False


def test_storage_and_core_modules_do_not_import_pickle() -> None:
    offenders = [
        str(path.relative_to(_SRC_ROOT))
        for path in (*_python_files(_STORAGE_ROOT), *_python_files(_CORE_ROOT))
        if _imports_pickle(path)
    ]
    assert offenders == [], f"pickle import forbidden in persistence path: {offenders}"


def test_serialize_round_trip_is_json_text_not_pickle() -> None:
    from agentreplay.core.recorder import Recorder

    recorder = Recorder()
    with recorder.trace("sec") as trace:
        with recorder.span("s"):
            pass
    payload = dumps_trace(trace)
    assert isinstance(payload, str)
    assert payload.lstrip().startswith("{")
    assert b"\x80" not in payload.encode("utf-8")  # pickle protocol marker
    restored = loads_trace(payload)
    assert restored.id == trace.id


def test_allow_live_defaults_are_false() -> None:
    config = AgentReplayConfig.defaults()
    assert config.allow_live_replay is False
    assert config.redaction_enabled is True

    from agentreplay.core.recorder import Recorder

    recorder = Recorder()
    with recorder.trace("offline-default") as trace:
        with recorder.span("s"):
            pass
    session = ReplaySession.from_trace(trace)
    assert session.allow_live is False
