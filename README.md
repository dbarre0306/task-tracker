# Team Task Tracker

FastAPI + SQLAlchemy backend (Slack-style RPC API, vertical slices, hexagonal DB access) and a
React + TypeScript frontend (Vite, shadcn/ui, Redux Toolkit/RTK Query).

## Quick start

```sh
make up                      # db, api, frontend -> http://localhost:5173
```

Without Docker for the apps (Postgres still in Docker):

```sh
docker compose up -d db
cd backend && cp .env.example .env && uv sync && uv run alembic upgrade head
uv run uvicorn app.main:app --reload      # http://localhost:8000/docs
cd frontend && pnpm install && pnpm dev   # http://localhost:5173
```

## Make targets

`up`, `down`, `backend-test`, `frontend-test`, `lint`, `migrate`, `api-types`, `seed`.

## Layout

- `backend/` — uv-managed Python project. One folder per use case under `app/features/`;
  all SQLAlchemy code in `app/persistence/`.
- `frontend/` — Vite app; API client generated from the backend OpenAPI schema (`make api-types`).
