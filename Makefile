.PHONY: help install install-dev test lint format typecheck docs clean check

PYTHON ?= python
PIP ?= $(PYTHON) -m pip

help:
	@echo "AgentReplay development commands"
	@echo ""
	@echo "  make install       Install package in editable mode"
	@echo "  make install-dev   Install package with development extras"
	@echo "  make test          Run pytest"
	@echo "  make lint          Run Ruff linter"
	@echo "  make format        Run Ruff formatter"
	@echo "  make typecheck     Run Mypy"
	@echo "  make docs          Build MkDocs site"
	@echo "  make check         Run lint, typecheck, and tests"
	@echo "  make clean         Remove build and cache artifacts"

install:
	$(PIP) install -e .

install-dev:
	$(PIP) install -e ".[dev]"

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check src tests

format:
	$(PYTHON) -m ruff format src tests
	$(PYTHON) -m ruff check --fix src tests

typecheck:
	$(PYTHON) -m mypy src

bench:
	$(PYTHON) scripts/benchmark_storage.py

docs:
	$(PYTHON) -m mkdocs build

check: lint typecheck test

clean:
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage coverage.xml site
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
