"""Unit tests for optional integration namespace (AR-110/111)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from agentreplay.integrations import Adapter, AdapterInfo
from agentreplay.integrations._optional import missing_extra_message, require_module
from agentreplay.integrations.openai import OPENAI_ADAPTER_INFO, OpenAIAdapter


def test_adapter_protocol_and_info() -> None:
    assert OPENAI_ADAPTER_INFO.extra == "openai"
    assert OPENAI_ADAPTER_INFO.status == "experimental"
    adapter = OpenAIAdapter()
    assert isinstance(adapter, Adapter)
    assert isinstance(adapter.info, AdapterInfo)


def test_require_module_missing_extra_message() -> None:
    with pytest.raises(ImportError, match="agentreplay\\[openai\\]"):
        require_module(
            "agentreplay_definitely_missing_pkg_xyz", extra="openai", package="openai"
        )
    assert "pip install" in missing_extra_message(extra="openai", package="openai")


def test_core_package_does_not_import_vendor_sdks() -> None:
    """Guard: agentreplay root and core modules must not import openai/langchain."""
    root = Path(__file__).resolve().parents[2] / "src" / "agentreplay"
    banned = {"openai", "langchain", "langchain_core", "llama_index"}
    offenders: list[str] = []
    for path in root.rglob("*.py"):
        if "integrations" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".", 1)[0]
                    if top in banned:
                        offenders.append(f"{path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".", 1)[0]
                if top in banned:
                    offenders.append(f"{path.name}: from {node.module}")
    assert not offenders, offenders


def test_pyproject_declares_openai_extra() -> None:
    text = (Path(__file__).resolve().parents[2] / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert "openai = [" in text
    assert "openai>=" in text or "openai>=" in text.replace(" ", "")
