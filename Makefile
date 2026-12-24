# One entry point for local work and CI. Recipes use POSIX sh (Git Bash on Windows).
.PHONY: install dev test test-api test-web data bench lint audit

install:
	uv sync
	npm --prefix web ci

## API on :8000 and web on :3000; Ctrl+C stops both
dev:
	trap 'kill 0' INT TERM; \
	uv run uvicorn api.main:app --reload --port 8000 & \
	npm --prefix web run dev -- --port 3000 & \
	wait

test: test-api test-web

test-api:
	uv run pytest

test-web:
	npm --prefix web test

## Download datasets into data/ (git-ignored)
data:
	uv run python -m bench.data

## Full benchmark; writes results/*.csv
bench:
	uv run python -m bench
	uv run python -m bench.evidence
	uv run python -m bench.report

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	npm --prefix web run lint
	npm --prefix web run typecheck

audit:
	uv run pip-audit --skip-editable
	npm --prefix web audit --audit-level=high
