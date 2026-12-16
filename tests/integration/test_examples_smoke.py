"""Smoke-run example scripts without live network (AR-150/151/152)."""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path

_EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def test_basic_recording_example_runs() -> None:
    script = _EXAMPLES / "basic_recording" / "main.py"
    runpy.run_path(str(script), run_name="__main__")


def test_custom_agent_example_runs() -> None:
    script = _EXAMPLES / "custom_agent" / "main.py"
    runpy.run_path(str(script), run_name="__main__")


def test_replay_regression_example_runs() -> None:
    script = _EXAMPLES / "replay_regression" / "main.py"
    runpy.run_path(str(script), run_name="__main__")


def test_openai_adapter_example_runs() -> None:
    script = _EXAMPLES / "openai_adapter" / "main.py"
    runpy.run_path(str(script), run_name="__main__")


def test_langchain_adapter_example_runs() -> None:
    script = _EXAMPLES / "langchain_adapter" / "main.py"
    runpy.run_path(str(script), run_name="__main__")


def test_replay_regression_pytest_example_passes() -> None:
    path = _EXAMPLES / "replay_regression" / "test_regression_example.py"
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", str(path), "-q"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
