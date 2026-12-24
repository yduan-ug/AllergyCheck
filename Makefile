.PHONY: setup lint format typecheck test eval db-up db-down

setup:  ## install dependencies and start Postgres with pgvector
	uv sync
	docker compose -f infra/docker-compose.yml up -d --wait

lint:  ## ruff check and format check
	uv run ruff check .
	uv run ruff format --check .

format:  ## apply ruff fixes and formatting
	uv run ruff check --fix .
	uv run ruff format .

typecheck:  ## mypy, strict
	uv run mypy

test:  ## unit tests only, no network, no database
	uv run pytest

eval:  ## run the golden set, fail on any gate (fails until golden cases exist)
	uv run python -m evals.runner --cases evals/cases/dev

db-up:
	docker compose -f infra/docker-compose.yml up -d --wait

db-down:
	docker compose -f infra/docker-compose.yml down
