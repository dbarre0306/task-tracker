.PHONY: up down backend-test frontend-test lint migrate api-types seed

up:
	docker compose up --build

down:
	docker compose down

backend-test:
	cd backend && uv run pytest

frontend-test:
	cd frontend && pnpm test

lint:
	cd backend && uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports
	cd frontend && pnpm lint && pnpm typecheck

migrate:
	cd backend && uv run alembic upgrade head

api-types:
	cd backend && uv run python scripts/export_openapi.py
	cd frontend && pnpm api:generate

seed:
	cd backend && uv run python scripts/seed.py
