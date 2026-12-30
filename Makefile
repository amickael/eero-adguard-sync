# Makefile for eero-sync - developer task runner
#
# Run `make help` for the list of targets, or open the project
# in VS Code and use the make: tasks / debug configs under .vscode.
#
# Extra CLI flags can be forwarded to the run/sync/clear targets via ARGS.

.DEFAULT_GOAL := help
PYTHON ?= $(shell command -v python3 >/dev/null 2>&1 && printf 'python3' || printf 'python')
PIP ?= pip
# Extra arguments forwarded to the CLI targets (run/sync/clear).
ARGS ?=

.PHONY: help venv install install-dev dev lock lint format format-unsafe fmt test test-fast check run sync clear build publish clean distclean

help: ## Show this help
	@printf '%s\n' \
		'Usage: make [target] [ARGS=...]' \
		'' \
		'Developer targets:' \
		'  help         Show this help (default target)' \
		'  venv         Create an isolated .venv with project + dev dependencies' \
		'  install      Install the package in editable mode (pip install -e .)' \
		'  install-dev  Install the package plus dev deps, pinned by requirements-dev.lock' \
		'  dev          Alias for install-dev' \
		'  lock         Re-pin requirements*.lock from pyproject.toml' \
		'  lint         Lint the project with ruff' \
		'  format       Auto-fix and lint with ruff (alias: fmt)' \
		'  test         Run the test suite with pytest' \
		'  test-fast    Run the test suite quickly (quiet mode)' \
		'  check        Run lint + test - a local CI gate' \
		'  run          Run the CLI, e.g. make run ARGS=--version' \
		'  sync         Run the sync CLI subcommand, e.g. make sync ARGS=...' \
		'  clear        Run the clear CLI subcommand, e.g. make clear ARGS=...' \
		'  build        Build sdist + wheel with python3 -m build' \
		'  publish      Upload the built artifacts to PyPI with twine' \
		'  clean        Remove build artifacts, caches, and egg-info' \
		'  distclean    clean, plus editor/linter caches' \
		'' \
		'Tips:' \
		'  - In VS Code, run the make: tasks from the Command Palette' \
		'    (Cmd/Ctrl+Shift+P, then Tasks: Run Task).' \
		'  - Use the Run eero_dns_sync CLI and Debug launch configs' \
		'    from the Debug panel.' \
		'  - Override the interpreter: make PYTHON=python3.11 install' \
		'  - Loose dev install (no lock): pip install -e ".[dev]"' \
		'  - For a clean, reproducible env, use: make venv (a compatible pytest)'

install: ## Install the package in editable mode
	$(PYTHON) -m pip install -e .

install-dev: ## Install the package plus pinned dev dependencies (lock file)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e . -r requirements-dev.lock

dev: install-dev ## Alias: install the package plus pinned dev dependencies

lock: ## Re-pin requirements*.lock from pyproject.toml
	$(PYTHON) -m piptools compile --strip-extras --upgrade \
		pyproject.toml --output-file requirements.lock
	$(PYTHON) -m piptools compile --strip-extras --upgrade --all-extras \
		pyproject.toml --output-file requirements-dev.lock

venv: ## Create an isolated .venv with project + dev dependencies
	$(PYTHON) -m venv .venv
	.venv/bin/python -m pip install -q --upgrade pip
	.venv/bin/python -m pip install -q -e . -r requirements-dev.lock
	echo 'Use it:  source .venv/bin/activate   or   make PYTHON=.venv/bin/python test'


lint: ## Lint the project with ruff
	$(PYTHON) -m ruff check .

format: ## Auto-fix and lint with ruff
	$(PYTHON) -m ruff check --fix .

format-unsafe: ## Auto-fix and lint with ruff without safety checks
	$(PYTHON) -m ruff check --fix --unsafe-fixes .

fmt: format ## Alias for format

test: ## Run the test suite with pytest
	$(PYTHON) -m pytest

test-fast: ## Run the test suite quickly
	$(PYTHON) -m pytest -q --no-header

check: lint test ## Lint and run the test suite (local CI gate)

run: ## Run the CLI (e.g. make run ARGS='--version')
	$(PYTHON) -m eero_dns_sync $(ARGS)

sync: ## Run the sync CLI subcommand (extra flags via ARGS)
	$(PYTHON) -m eero_dns_sync sync $(ARGS)

clear: ## Run the clear CLI subcommand (extra flags via ARGS)
	$(PYTHON) -m eero_dns_sync clear $(ARGS)

build: ## Build distribution artifacts (sdist + wheel)
	$(PYTHON) -m build

publish: build ## Upload the artifacts to PyPI with twine
	$(PYTHON) -m twine upload dist/*

clean: ## Remove build artifacts, caches, and egg-info
	rm -rf build/ dist/ *.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +

distclean: clean ## clean, plus editor/linter caches
	rm -rf .mypy_cache .cache
