"""Basic package import and metadata tests."""

from __future__ import annotations

import agentreplay


def test_package_importable() -> None:
    assert agentreplay.__version__


def test_version_format() -> None:
    assert agentreplay.__version__ == "0.1.0"
    parts = agentreplay.__version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)


def test_public_all_contains_version() -> None:
    assert "__version__" in agentreplay.__all__
