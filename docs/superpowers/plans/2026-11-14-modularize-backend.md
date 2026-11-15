# Modularize the backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reorganize `backend/app` from layer-first to module-first (`users`, `auth`, `registration`, `health`), each with its own domain, features, tables, repositories and SQL unit of work, with no schema or API change.

**Architecture:** One request-scoped `AsyncSession` (FastAPI dependency `get_session`, cached per request) is shared by every module's unit of work, so cross-module work stays one transaction. Each module's `SqlUnitOfWork` subclasses a shared `BaseSqlUnitOfWork` and exposes only its repositories; `auth` composes the users repository, `registration` composes the users and auth ones. Dependency order `registration -> auth -> users`, `health` independent, enforced by import-linter `layers`/`forbidden` contracts and an AST test.

**Tech Stack:** FastAPI, SQLAlchemy 2.0 async (imperative mappers), Alembic, pytest, import-linter, mypy, ruff, uv.

**Spec:** `docs/superpowers/specs/2026-11-14-modularize-backend-design.md`

## Global Constraints

All commands run from `backend/` via `uv run` (never pip). Paths below are relative to `backend/` unless prefixed `app/`-less.

- No schema change: `alembic revision --autogenerate` on a migrated DB yields an empty migration; `migrations/versions/*` untouched.
- No API change: after `make api-types` (repo root) `git diff --stat backend/openapi.json frontend/src/api/generated.ts` is empty. RPC names stay `auth.login`, `auth.logout`, `auth.refresh`, `auth.me`, `auth.register`.
- All existing tests keep passing, moved next to their code, not rewritten to be weaker. Baseline: backend 109 passed, frontend 32 passed.
- `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports` pass after every task.
- Use `git mv` for moves. Keep `__init__.py` in every package. Do NOT commit or create PRs unless the user says so (CLAUDE.md); each task ends with a green-suite checkpoint, not a commit.
- Handlers/ports framework-free; only `endpoint.py` imports persistence; slices never import other slices; no `relationship()` across aggregate roots; SQLAlchemy 2.0 `select()` style only; no SQLite.
- A module may import only the `domain` and `persistence` of a *lower* module (`users` < `auth` < `registration`); never another module's `features`.
- Unit-of-work class names: `UsersSqlUnitOfWork`, `AuthSqlUnitOfWork`, `RegistrationSqlUnitOfWork`, `HealthSqlUnitOfWork`; each module's `persistence/unit_of_work.py` also defines `get_uow`.

## Review Focus

1. **Shared transaction across modules:** registering a user whose credential insert fails must leave no `users` row (one session, one rollback).
2. **Same session per request:** two modules' `get_uow` dependencies resolved in one request share one `AsyncSession` (else cross-module commits silently split).
3. **Mapper idempotence and completeness:** `start_mappers()` called twice, or only the module under test mapped, must not raise; the app maps all modules exactly once.
4. **Boundary rules actually bite:** a lower module importing a higher one, a slice importing another slice, or a module importing another module's `features` must fail the linter/architecture test.
5. **Alembic sees every table:** importing only `app.modules.users.persistence.tables` still lets `refresh_tokens`/`password_credentials` resolve their `users.id` foreign key at migration time (env imports all modules' tables).

---

### Task 1: Shared persistence plumbing

**Files:**
- Create: `app/persistence/metadata.py`, `app/bootstrap.py`, `app/persistence/tests/test_session.py`
- Modify: `app/persistence/tables.py` (import metadata/timestamps from `metadata.py`), `app/persistence/unit_of_work.py` (introduce `BaseSqlUnitOfWork`; old `SqlUnitOfWork` subclasses it, unchanged public behavior), `app/persistence/session.py` (add `get_session`)

**Interfaces:**
- Produces: `app.persistence.metadata.metadata: MetaData` (existing naming convention), `app.persistence.metadata.timestamps() -> tuple[Column[Any], Column[Any]]` (the old `_timestamps`).
- Produces: `app.persistence.unit_of_work.BaseSqlUnitOfWork(session: AsyncSession)` with `session` attribute and `async commit()` (existing StaleData/IntegrityError translation), `async rollback()`, `async flush()` (docstring about no-relationship insert ordering moves here).
- Produces: `app.persistence.session.get_session() -> AsyncIterator[AsyncSession]`: opens `get_sessionmaker()()`, yields, `rollback()` in `finally` (comment: no-op after commit).
- Produces: `app.bootstrap.start_mappers() -> None` — for now calls the existing `app.persistence.mappers.start_mappers()`; later tasks add each module's.

- [ ] **Step 1: Write failing test** in `app/persistence/tests/test_session.py` (marked `db`): `test_get_session_is_shared_within_one_request` builds a throwaway `FastAPI()` with a route depending on two separate dependencies that each take `session: AsyncSession = Depends(get_session)` and returns `a is b`; asserts the response JSON is `true`. Second test `test_get_session_rolls_back_uncommitted_work`: drive the async generator manually, add a row via `session.execute(text(...))`-free path (add a `users` row via the old `SqlUnitOfWork` then exit generator without commit), assert a fresh session cannot see it.
- [ ] **Step 2: Run** `uv run pytest app/persistence/tests/test_session.py -v`. Expected: FAIL (`get_session` missing).
- [ ] **Step 3: Implement** the Interfaces above. Move `MetaData`/naming convention and `_timestamps` into `metadata.py` (rename `timestamps`), make `tables.py` import them, keep `tables.py` table definitions in place for now. Make `main.py` call `app.bootstrap.start_mappers`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all 111 pass (109 + 2 new); then the lint/type commands from Global Constraints pass.
- [ ] **Step 5: Checkpoint** `git status` shows only intended files; no commit.

---

### Task 2: `users` module

**Files:**
- Create: `app/modules/__init__.py`, `app/modules/users/{__init__.py,domain/__init__.py,features/__init__.py,persistence/__init__.py}`, `app/modules/users/persistence/{tables.py,mappers.py,unit_of_work.py}`, `app/modules/users/persistence/tests/{__init__.py,conftest.py}`
- Move (`git mv`): `app/shared/domain/entities/user.py` -> `app/modules/users/domain/user.py`; `app/persistence/repositories/users.py` -> `app/modules/users/persistence/repository.py`; `app/features/auth/me/` -> `app/modules/users/features/me/` (including `tests/`); `app/persistence/tests/test_users_repository.py` -> `app/modules/users/persistence/tests/`
- Modify: `app/persistence/tables.py` (remove `users`), `app/persistence/mappers.py` (remove `User` mapping), old `app/persistence/unit_of_work.py` (its `users` attribute now imports the repository from its new path — temporary, removed in Task 3), `app/routers.py`, `app/bootstrap.py`, `tests/factories.py`, `tests/test_ports_satisfied.py`, `app/features/auth/*/` imports of `User`

**Interfaces:**
- Produces: `app.modules.users.domain.user.User` (unchanged signature `User(email, full_name, is_active=True, id=None, created_at=None, updated_at=None)`, `User.create(email: Email, full_name: str)`).
- Produces: `app.modules.users.persistence.tables.users` (declared on the shared `metadata`, using `timestamps()`).
- Produces: `app.modules.users.persistence.mappers.start_mappers() -> None` (idempotent; maps `User`).
- Produces: `app.modules.users.persistence.repository.SqlUserRepository(session)` (`get`, `get_by_email`, `add` as today).
- Produces: `app.modules.users.persistence.unit_of_work.UsersSqlUnitOfWork(session)` (attr `users: SqlUserRepository`, inherits Base) and `get_uow(session: AsyncSession = Depends(get_session)) -> UsersSqlUnitOfWork`.
- Produces: pytest fixture `uow` in `app/modules/users/persistence/tests/conftest.py` yielding a `UsersSqlUnitOfWork` over a real session (mirror today's `app/persistence/tests/conftest.py`).

- [ ] **Step 1: Write failing test:** in `app/modules/users/persistence/tests/test_mappers.py`, `test_start_mappers_is_idempotent` calls `start_mappers()` twice and asserts no exception; `test_users_uow_exposes_only_users` asserts `UsersSqlUnitOfWork(cast(AsyncSession, None))` has `users` and no `refresh_tokens`/`password_credentials` attribute.
- [ ] **Step 2: Run** `uv run pytest app/modules/users -v`. Expected: FAIL (modules missing).
- [ ] **Step 3: Implement** the moves and Interfaces. `me`'s endpoint depends on `get_uow` from `app.modules.users.persistence.unit_of_work`; its tests use `UsersSqlUnitOfWork`. Update `routers.py` to import `me` from the new path. Make `bootstrap.start_mappers()` also call the users `start_mappers`. Add `app/modules/users/features/me` to `tests/test_ports_satisfied.py` as `MeUoW` satisfied by `UsersSqlUnitOfWork`. Update every `from app.shared.domain.entities.user import User` to the new path (login/refresh/register ports, handlers, tests, `tests/factories.py`).
- [ ] **Step 4: Run** `uv run pytest -q` and the lint/type commands. Expected: all pass (113 incl. the two new users tests; `test_users_repository` still green from its new location). Old `.importlinter` contracts still pass because `app.features`/`app.persistence` still exist.
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 3: `auth` module

**Files:**
- Create: `app/modules/auth/{__init__.py,domain/__init__.py,features/__init__.py,persistence/__init__.py}`, `app/modules/auth/persistence/{tables.py,mappers.py,unit_of_work.py}`, `app/modules/auth/persistence/tests/{__init__.py,conftest.py}`
- Move: `app/shared/domain/entities/{password_credential.py,refresh_token.py}` -> `app/modules/auth/domain/`; `app/persistence/repositories/{password_credentials.py,refresh_tokens.py}` -> `app/modules/auth/persistence/repositories/` (package with those two files); `app/features/auth/{login,logout,refresh}/` -> `app/modules/auth/features/` (with `tests/`); `app/persistence/tests/{test_password_credentials_repository.py,test_refresh_tokens_repository.py}` -> `app/modules/auth/persistence/tests/`
- Modify: `app/persistence/tables.py` (remove `password_credentials`, `refresh_tokens`), `app/persistence/mappers.py`, `app/routers.py`, `app/bootstrap.py`, `tests/factories.py`, `tests/test_ports_satisfied.py`, `app/features/auth/register/*` (imports only; moves in Task 4)

**Interfaces:**
- Consumes: `UsersSqlUnitOfWork`'s `SqlUserRepository` from Task 2; `get_session`, `BaseSqlUnitOfWork` from Task 1.
- Produces: `app.modules.auth.domain.password_credential.PasswordCredential`, `app.modules.auth.domain.refresh_token.RefreshToken` (unchanged signatures).
- Produces: `app.modules.auth.persistence.tables.{password_credentials, refresh_tokens}` (FK to `"users.id"` by string).
- Produces: `app.modules.auth.persistence.mappers.start_mappers()` (idempotent).
- Produces: `AuthSqlUnitOfWork(session)` with attrs `users: SqlUserRepository`, `password_credentials: SqlPasswordCredentialRepository`, `refresh_tokens: SqlRefreshTokenRepository`, plus `get_uow(session=Depends(get_session)) -> AuthSqlUnitOfWork`, in `app/modules/auth/persistence/unit_of_work.py`.
- Produces: `uow` pytest fixture for auth persistence tests yielding `AuthSqlUnitOfWork`.

- [ ] **Step 1: Write failing test:** in `app/modules/auth/persistence/tests/test_unit_of_work.py` (db): `test_auth_uow_shares_session_with_users_repo` asserts `uow.users._session is uow.session` and that a user added through `uow.users` plus a credential through `uow.password_credentials` (after `await uow.flush()`) commit together and are readable back.
- [ ] **Step 2: Run** `uv run pytest app/modules/auth -v`. Expected: FAIL.
- [ ] **Step 3: Implement** moves and Interfaces. Slices' endpoints use the auth `get_uow`/`AuthSqlUnitOfWork`; their existing tests (`FakeUoW`s, endpoint tests, `test_concurrency.py`) change only imports (`start_mappers` from `app.bootstrap`, tables from the module, `AuthSqlUnitOfWork`). Add `LoginUoW`, `LogoutUoW`, `RefreshUoW` lines to `tests/test_ports_satisfied.py` against `AuthSqlUnitOfWork`. Keep the old shared `SqlUnitOfWork` alive (its repositories now imported from the new module paths) until Task 4 moves register, so register keeps working in between.
- [ ] **Step 4: Run** `uv run pytest -q` and lint/type commands. Expected: all pass.
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 4: `registration` module

**Files:**
- Create: `app/modules/registration/{__init__.py,features/__init__.py,persistence/__init__.py}`, `app/modules/registration/persistence/unit_of_work.py`, `app/modules/registration/persistence/tests/{__init__.py,conftest.py,test_unit_of_work.py}`
- Move: `app/features/auth/register/` -> `app/modules/registration/features/register/` (with `tests/`)
- Modify: `app/routers.py`, `tests/test_ports_satisfied.py`; delete the old shared `SqlUnitOfWork` class and `app/persistence/repositories/` once unused

**Interfaces:**
- Consumes: `SqlUserRepository` (users), `SqlPasswordCredentialRepository` (auth), `BaseSqlUnitOfWork`, `get_session`.
- Produces: `RegistrationSqlUnitOfWork(session)` with attrs `users`, `password_credentials` over the same session; inherits `commit`, `rollback`, `flush`; and `get_uow(session=Depends(get_session)) -> RegistrationSqlUnitOfWork`.

- [ ] **Step 1: Write failing test** (db) `test_failed_credential_insert_rolls_back_user`: add a credential row with email `taken@example.test` for an existing user via the auth uow and commit; then with `RegistrationSqlUnitOfWork` add a new `User` (different `users.email`), `await flush()`, add a `PasswordCredential` with email `taken@example.test`, assert `await commit()` raises `DomainValidationError` with code `email_taken`, then in a fresh session assert no `users` row exists for the new user's id.
- [ ] **Step 2: Run** `uv run pytest app/modules/registration -v`. Expected: FAIL.
- [ ] **Step 3: Implement** class + `get_uow`; register endpoint and tests switch imports; the RPC method stays `auth.register` (response/request schemas unchanged); the handler keeps `await uow.flush()` between the user and credential adds.
- [ ] **Step 4: Run** `uv run pytest -q` and lint/type commands. Expected: all pass; `app/features/auth/` is now empty and is deleted.
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 5: `health` module

**Files:**
- Create: `app/modules/health/{__init__.py,features/__init__.py,persistence/__init__.py}`, `app/modules/health/persistence/unit_of_work.py`
- Move: `app/features/health/{api_test,liveness,readiness}/` -> `app/modules/health/features/` (with `tests/`)
- Modify: `app/routers.py`, `tests/test_ports_satisfied.py`; delete `app/features/` entirely

**Interfaces:**
- Produces: `HealthSqlUnitOfWork(session)` (inherits Base; adds `async ping() -> None` running `SELECT 1`) and `get_uow(session=Depends(get_session)) -> HealthSqlUnitOfWork`.

- [ ] **Step 1: Write failing test** (db) in `app/modules/health/persistence/tests/test_unit_of_work.py`: `test_ping_succeeds_against_database` awaits `HealthSqlUnitOfWork(session).ping()`; non-db: `test_health_uow_has_no_repositories` asserts no `users` attribute.
- [ ] **Step 2: Run** `uv run pytest app/modules/health -v`. Expected: FAIL.
- [ ] **Step 3: Implement**; readiness endpoint uses health `get_uow`. Remove `ping` from the shared base (only health has it).
- [ ] **Step 4: Run** `uv run pytest -q` and lint/type commands. Expected: all pass.
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 6: Remove leftovers, rewire Alembic, enforce boundaries, document

**Files:**
- Delete: `app/persistence/tables.py`, `app/persistence/mappers.py`, `app/persistence/repositories/`, `app/shared/domain/entities/`, any other emptied old paths
- Modify: `migrations/env.py`, `.importlinter`, `tests/test_architecture.py`, `../CLAUDE.md`, `app/persistence/errors.py` (docstring/comment only if it references moved files)

**Interfaces:**
- Produces: `tests/test_architecture.py::find_violations(modules_root: Path) -> list[str]`: for every `.py` under `<modules_root>/<module>/features/<slice>/`, returns one string per import of (a) another slice's module or (b) another module's `features` package; imports of a module's own `domain`/`persistence` are fine.

- [ ] **Step 1: Write failing tests** in `tests/test_architecture.py`: `test_real_tree_has_no_violations` (`find_violations(<real app/modules>) == []`); `test_detects_slice_importing_other_slice`, `test_detects_cross_module_features_import`, `test_allows_importing_lower_module_persistence` — each builds a tiny tree under `tmp_path` with the offending/allowed import and asserts the returned list.
- [ ] **Step 2: Run** `uv run pytest tests/test_architecture.py -v`. Expected: FAIL (`find_violations` missing).
- [ ] **Step 3: Implement** `find_violations` (reuse the existing AST import walker). Rewrite `.importlinter`: contracts `domain-is-pure` (sources `app.modules.*.domain`, `app.shared.domain`; forbid fastapi, sqlalchemy, pydantic, httpx, jwt, argon2, `app.persistence`, `app.modules.*.persistence`, `app.shared.http`), `persistence-isolated` (sources `app.persistence`, `app.modules.*.persistence`; forbid `app.modules.*.features`, `app.shared.http`, fastapi except where the module `unit_of_work.py` needs `fastapi.Depends` — if the wildcard cannot express that exception, drop `fastapi` from this contract and state so in a comment), `pure-handlers-and-ports` (`app.modules.*.features.*.handler`/`.ports`; forbid fastapi, sqlalchemy, pydantic, `app.persistence`, `app.modules.*.persistence`), `module-layers` (type `layers`: `app.modules.registration` / `app.modules.auth` / `app.modules.users`), and `health-independent` (health forbids importing users/auth/registration, and each of those forbids importing health). Rewrite `migrations/env.py` to import `metadata` from `app.persistence.metadata` and import each module's `persistence.tables` for side effects (comment why). Update `CLAUDE.md` "Backend architecture" (module layout, dependency order, shared session, new-slice checklist, `routers.py` per-module).
- [ ] **Step 4: Verify the rules bite:** temporarily add `from app.modules.registration.persistence import unit_of_work  # noqa` to `app/modules/users/persistence/repository.py`; run `uv run lint-imports`. Expected: FAIL naming `module-layers`. Revert. Then add `from app.modules.auth.features.login import handler` to a registration slice; run `uv run pytest tests/test_architecture.py::test_real_tree_has_no_violations`. Expected: FAIL. Revert.
- [ ] **Step 5: Final verification:**
  - `uv run pytest -q` — all pass (backend ≥ 109 + new tests).
  - `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports` — clean.
  - From repo root `make db-reset`, then in `backend/` `uv run alembic upgrade head && uv run alembic revision --autogenerate -m "check" --rev-id 9999` — the generated file's `upgrade()`/`downgrade()` contain only `pass`; delete that file.
  - `make api-types && git diff --stat backend/openapi.json frontend/src/api/generated.ts` — empty.
  - `cd frontend && pnpm test` — 32 pass.
  - `ls app app/persistence` — `app/features` is gone and `app/persistence` holds only `metadata.py`, `session.py`, `unit_of_work.py`, `errors.py`, `keyset.py`, `soft_delete.py`, `tests/`.
- [ ] **Step 6: Checkpoint** `git status`; report results to the user; no commit.
