.PHONY: up down backend-test frontend-test lint migrate api-types seed db-up db-down db-reset db-reset-dev migrate-dev seed-dev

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

# Local dev database used by the IDE debugger (separate from `tracker` and `tracker_test`).
DEV_DB_URL = postgresql+asyncpg://tracker:tracker@localhost:5432/tracker_dev
PSQL = docker compose exec -T db psql -U tracker -d postgres -v ON_ERROR_STOP=1

db-up:
	docker compose up -d db --wait

db-down:
	docker compose stop db

migrate-dev: db-up
	cd backend && DATABASE_URL=$(DEV_DB_URL) uv run alembic upgrade head

seed-dev: db-up
	cd backend && DATABASE_URL=$(DEV_DB_URL) uv run python scripts/seed.py

db-reset-dev: db-up
	$(PSQL) -c 'DROP DATABASE IF EXISTS tracker_dev WITH (FORCE)'
	$(PSQL) -c 'CREATE DATABASE tracker_dev OWNER tracker'
	$(MAKE) migrate-dev seed-dev

# Recreates `tracker` (compose/app default) and `tracker_test`; pytest re-migrates the latter itself.
db-reset: db-up
	$(PSQL) -c 'DROP DATABASE IF EXISTS tracker WITH (FORCE)'
	$(PSQL) -c 'DROP DATABASE IF EXISTS tracker_test WITH (FORCE)'
	$(PSQL) -c 'CREATE DATABASE tracker OWNER tracker'
	$(PSQL) -c 'CREATE DATABASE tracker_test OWNER tracker'
	$(MAKE) migrate seed
