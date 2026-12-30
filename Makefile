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

.PHONY: help venv install install-dev dev lint format fmt test test-fast check run sync clear build publish clean distclean

help: ## Show this help
	@printf '%s\n' \
		'Usage: make [target] [ARGS=...]' \
		'' \
		'Developer targets:' \
		'  help         Show this help (default target)' \
		'  venv         Create an isolated .venv with project + dev dependencies' \
		'  install      Install the package in editable mode (pip install -e .)' \
		'  install-dev  Install the package plus dev/quality/build dependencies' \
		'  dev          Alias for install-dev' \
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
		'  - For a clean, reproducible env, use: make venv (a compatible pytest)'

install: ## Install the package in editable mode
	$(PYTHON) -m pip install -e .

install-dev: install ## Install the package plus dev dependencies
	$(PYTHON) -m pip install -r requirements-dev.txt

dev: install-dev ## Alias: install the package plus dev dependencies

venv: ## Create an isolated .venv with project + dev dependencies
	$(PYTHON) -m venv .venv
	.venv/bin/python -m pip install -q --upgrade pip
	.venv/bin/python -m pip install -q -e . -r requirements-dev.txt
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
