# CLAUDE.md

Monorepo: `backend/` (FastAPI + SQLAlchemy 2.0 async, managed with **uv**) and `frontend/` (React + TS, Vite, **pnpm**).

## Git workflow

Agents must never commit or create a PR unless explicitly instructed to. Never do either automatically (e.g. after finishing a task); leave changes uncommitted in the working tree.

## Commands

Postgres must be running for DB tests and the app: `docker compose up -d db` (creates `tracker` and `tracker_test`). Docker here is provided by OrbStack (`orbctl start`).

Top level: `make up|down|migrate|lint|backend-test|frontend-test|api-types`.

Backend (run from `backend/`, always via uv — never pip):

- `uv run uvicorn app.main:app --reload`
- `uv run pytest` · `uv run pytest -m "not db"` (no Postgres) · `uv run pytest -m db`
- Single test: `uv run pytest app/features/health/readiness/tests/test_handler.py::test_ready_when_db_answers`
- `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports`
- `uv run alembic upgrade head` · `uv run alembic revision --autogenerate -m "..." --rev-id NNNN`
- `uv run python scripts/export_openapi.py` → `backend/openapi.json`

Frontend (from `frontend/`): `pnpm dev`, `pnpm test` (single file: `pnpm vitest run src/features/home/HomePage.test.tsx`), `pnpm lint`, `pnpm typecheck`, `pnpm build`, `pnpm api:generate`.

After any change to a backend `endpoint.py`/`schemas.py`: `make api-types` and commit the regenerated `frontend/src/api/generated.ts` (CI fails on drift). Never hand-edit `generated.ts`.

## Backend architecture

**RPC, Slack-style API.** Every method is `POST /api/<family>.<method>` with all arguments in a JSON body; responses are `{"ok": true, ...}` or `{"ok": false, "error", "message", "details"}` with real HTTP statuses. Only `/healthz` and `/readyz` are plain `GET`s. Register methods only via `rpc_method(router, "tasks.create", response_model=...)` from `app/shared/http/rpc.py` (never raw `@router.post/get`); request models extend `RpcRequest` (forbids unknown fields), responses extend `OkResponse`. `operationId` is the method name lowerCamel without the dot (`tasksCreate`) — the frontend hooks derive from it. Errors are raised as domain exceptions (`app/shared/domain/errors.py`, stable `code`) and mapped to the envelope in `app/shared/http/errors.py`. The catch-all `/api/{path}` router (404 `unknown_method` / 405) must be included last in `main.py`. Note: FastAPI 0.162 wraps included routers in `_IncludedRouter`, so `app.routes` can't be scanned for `APIRoute`s — use `app.openapi()` or the `REGISTERED_METHODS` set.

**Vertical slices + hexagonal DB access only.** One RPC method = one folder `app/features/<area>/<slice>/` with `endpoint.py`, `schemas.py`, `handler.py`, `ports.py`, `events.py` (if it writes), `tests/`. Rules enforced by `.importlinter` and `tests/test_architecture.py`:

- Handlers/ports are framework-free: no FastAPI, SQLAlchemy, Pydantic, or `app.persistence`. A handler takes a command dataclass, the actor, and the unit of work typed as the slice's **port** (a `Protocol` with read-only `@property` members listing only what that use case needs).
- Only `endpoint.py` imports `app.persistence` (for `SqlUnitOfWork`/`get_uow`). Slices never import other slices; shared non-DB code goes to `app/shared/` only once a third slice needs it.
- All SQLAlchemy code (tables, imperative mappers, repositories, locking, keyset pagination, soft-delete listener) lives in `app/persistence/`. `app/shared/domain` is pure Python.
- New slice checklist: add its router to `app/routers.py` (explicit list, no autodiscovery) and a line to `tests/test_ports_satisfied.py` (mypy proves `SqlUnitOfWork` satisfies the port).
- Writing slices record their own audit entry and enqueue their own webhook events through the UoW and call `commit()` once. Lock order everywhere: project → membership → tasks. Optimistic locking via `version_id_col`; pessimistic via `with_for_update` inside repository methods only.

No SQLite anywhere (`with_for_update` is ignored by it). SQLAlchemy 2.0 `select()` style only.

## Testing notes

- `tests/conftest.py` points `DATABASE_URL` at `TEST_DATABASE_URL` before the app is imported, and `migrated_db` runs `alembic upgrade head` once per session (migrations are tested). `alembic/env.py` honors `ALEMBIC_DATABASE_URL`.
- Use the `client` fixture (no DB) or `db_client` (`@pytest.mark.db`). Handler tests use tiny in-memory fakes of the slice port. pytest runs with `--import-mode=importlib`, so test file names may repeat across slices.
- Frontend tests use Vitest + RTL + MSW 3 (`onUnhandledFrame`, not `onUnhandledRequest`); `baseApi` uses an absolute `window.location.origin` base URL so `fetch` works under jsdom.

## Frontend notes

- Server state lives in RTK Query (generated hooks injected into `baseApi`, enhanced in `src/api/enhanced.ts`); Redux slices hold client state only. All POST read methods are forced to queries in `openapi-config.ts` via an operation-id regex — extend it when adding read methods with new suffixes.
- shadcn style is `base-nova` (Base UI, not Radix): triggers use the `render` prop (e.g. `<Button render={<Link … />}>`), not `asChild`. Add components with `pnpm dlx shadcn@latest add <name>`.
- Vite proxies `/api`, `/healthz`, `/readyz` to `API_PROXY_TARGET` (default `http://localhost:8000`).
- pnpm 12 blocks dependency build scripts; approvals live in `frontend/pnpm-workspace.yaml` (`allowBuilds`). TypeScript is pinned to 6.0 because typescript-eslint doesn't support 7.
