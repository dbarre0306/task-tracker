# Modularize the backend

## Intent

The backend is organized by layer first (`app/features`, `app/persistence`, `app/shared/domain`).
Everything persistence-related lives in one place, so every new table, repository and unit-of-work
member lands in the same shared files, and the unit of work grows into a grab bag. The previous
change (splitting password credentials out of `users`) showed the cost: auth, users and registration
are separate concerns that happen to share files.

Reorganize by module first. A module owns a bounded area end to end: its domain, its features
(vertical slices) and its persistence. Modules depend on each other only in one direction.

## Goals

- `app/modules/<name>/` with `domain/`, `features/`, `persistence/`. Empty folders are omitted.
- Each module owns its tables (`persistence/tables.py`), mappers, repositories and its own
  `SqlUnitOfWork`.
- A one-way dependency order enforced by tooling, not convention.
- Behavior-preserving: no schema change, no API change, no test deleted for convenience.

## Non-goals

- No new features, no renamed RPC methods, no schema or migration change.
- No frontend change; `frontend/src/api/generated.ts` must not change.
- No change to the architectural rules inside a slice (see Rules kept).
- Not building OAuth. The registration module only makes room for it.

## Anti-goals

- Cross-module imports that bypass the layering (a module reaching into another module's
  `features/` or private persistence internals).
- A second `metadata` object or a per-module Alembic setup. Migrations stay linear and single.
- A "god" shared persistence package that quietly keeps every module's repository.

## Target layout

```
backend/app/
  modules/
    users/
      domain/            user.py                       (User)
      features/          me/                           (endpoint, handler, ports, schemas, tests)
      persistence/       tables.py, mappers.py, repository.py, unit_of_work.py, tests/
    auth/
      domain/            password_credential.py, refresh_token.py
      features/          login/, logout/, refresh/
      persistence/       tables.py, mappers.py, repositories (password_credentials, refresh_tokens),
                         unit_of_work.py, tests/
    registration/
      features/          register/
      persistence/       unit_of_work.py               (composes users + auth repositories)
    health/
      features/          api_test/, liveness/, readiness/
      persistence/       unit_of_work.py               (ping only)
  persistence/           shared plumbing only: session.py, metadata.py, base unit of work,
                         errors.py, keyset.py, soft_delete.py, tests for those
  shared/                unchanged (http/, security.py, clock.py, actor.py, logging.py,
                         domain/errors.py, domain/values.py)
  routers.py             explicit list, grouped per module
```

Placement decisions:

- `me` moves to `users` (it only reads users). Its RPC method stays `auth.me`; renaming it is a
  separate API change.
- `register` moves to `registration`. Its RPC method stays `auth.register`.
- `UserOut` in `shared/http/schemas.py` stays in shared (used by login, register and me).
- `current_actor` stays in `shared/http/auth.py`; it only decodes the JWT.

## Dependency rules

Order, lowest first: `users` <- `auth` <- `registration`. `health` is independent of all three.

- A module may import another module's `domain` and `persistence` only if that module is lower in
  the order. It never imports another module's `features`.
- A lower module never imports a higher one. Enforced with import-linter `layers` contracts
  (plus `forbidden` contracts for `features` access).
- No slice imports another slice, in any module. The AST check in `tests/test_architecture.py`
  is rewritten for `app/modules/*/features/*`.
- Cross-module database references are plain foreign key columns; no `relationship()` across
  aggregate roots (unchanged).

## Persistence design

- `app/persistence/metadata.py` holds the single `MetaData` (with the naming convention) and the
  `_timestamps()` helper. Each module's `tables.py` declares its tables on it. Alembic's `env.py`
  imports every module's `tables.py` so autogenerate sees everything.
- `app/persistence/session.py` provides one `AsyncSession` per request as a FastAPI dependency
  (`get_session`: yields the session, rolls back in `finally`, which is a no-op after commit).
  FastAPI caches the dependency per request, so every module's unit of work in one request shares
  the same session and one transaction.
- A base unit of work in `app/persistence/` provides `commit()` (with the existing
  IntegrityError/StaleDataError translation), `rollback()` and `flush()`. Module units of work
  subclass it and attach only that module's repositories. `get_uow` becomes a per-module dependency
  built from `get_session`.
- Registration's unit of work exposes `users` and `password_credentials`, using the repositories
  from the two lower modules over the same session. It keeps the single `commit()` and the
  explicit `flush()` between the user and credential inserts (mappers have no relationships, so
  the unit of work cannot order inserts by foreign key).
- Each module's `persistence/mappers.py` exposes `start_mappers()`; the app-level
  `start_mappers()` calls each module's, idempotently.
- Constraint-name translation in `errors.py` (`uq_users_email`, `uq_password_credentials_email`)
  stays a shared map unless the builder finds a clean per-module registration that keeps the
  behavior identical.
- Lock order (project -> membership -> tasks) and the soft-delete listener are unaffected.

## Rules kept

- Handlers and ports are framework-free: no FastAPI, SQLAlchemy, Pydantic or any `persistence`.
- Only `endpoint.py` imports persistence (now `app.modules.<m>.persistence`).
- One RPC method = one slice folder with `endpoint.py`, `schemas.py`, `handler.py`, `ports.py`,
  `events.py` if it writes, and `tests/`.
- `rpc_method(...)` registration, `operationId` naming and the catch-all router being last.
- New-slice checklist: add the router to `routers.py`, add a line to `tests/test_ports_satisfied.py`
  (each module's unit of work must satisfy its slices' ports; registration's unit of work
  satisfies the register port).
- `app.shared.domain` stays pure Python and holds only truly shared domain code
  (`errors.py`, `values.py`). Entities move into their module's `domain/`.

## Constraints and how to verify

- No schema change: `alembic upgrade head` on a fresh DB produces the same tables;
  `uv run alembic revision --autogenerate` produces an empty migration.
- No API change: `make api-types` produces no diff in `backend/openapi.json` or
  `frontend/src/api/generated.ts`.
- All existing tests pass (backend 109, frontend 32), moved next to their slices/modules rather than
  rewritten. `ruff`, `ruff format --check`, `mypy app tests` and `lint-imports` pass.
- The import-linter contracts and architecture test are updated first-class, not loosened:
  they must fail if a lower module imports a higher one, or a slice imports another slice.
- `CLAUDE.md`'s "Backend architecture" section is updated to describe modules.
- Do the move in small steps that each leave the suite green (module by module: users, auth,
  registration, health, then delete the emptied old locations), so the history stays reviewable.
  Use `git mv` so file history is preserved.

## Decided by the builder (calls made, change if you disagree)

- Empty `domain/` or `features/` folders are not created (registration has no domain; health has
  no domain).
- The public surface of a module is its `domain` and `persistence` packages by convention;
  linting enforces "no `features`" but not private-module-file access.
- Shared constraint-name map stays in `app/persistence/errors.py`.
- File naming inside a module's persistence (`repository.py` vs `repositories/`) follows
  whichever is simpler: one repository -> one file, several -> a `repositories/` package.

## Left to the builder

Exact import-linter contract syntax, the shape of the base unit of work, whether `get_session` lives
in `session.py` or its own file, and the order of the small steps.

## Out of scope (user will change afterward)

The user plans their own follow-up changes after this reorganization, including possibly the
`auth` -> `users` dependency. The layering should therefore be cheap to adjust: keep the rules in
one place (`.importlinter` and the architecture test).
