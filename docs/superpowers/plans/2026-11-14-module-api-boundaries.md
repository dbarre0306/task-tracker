# Module api boundaries and request-scoped commit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Other modules may import only a module's `api/` package, and every request commits (or rolls back) exactly once in the session dependency, never in handlers, units of work or apis.

**Architecture:** `get_session` (used through one shared alias `SessionDep`, `scope="function"`) commits when the endpoint returns and rolls back on any exception, translating SQLAlchemy conflicts into domain errors. `users/api` and `auth/api` expose frozen data types plus a framework-free `Protocol`, with a FastAPI dependency that builds the implementation over the request's session; consumers (auth slices, registration) call these apis instead of another module's repositories.

**Tech Stack:** FastAPI 0.162 (`Depends(scope="function")`), SQLAlchemy 2.0 async, pytest, import-linter, mypy, ruff, uv.

**Spec:** `docs/superpowers/specs/2026-11-14-module-api-boundaries-design.md` (builds on `2026-11-14-modularize-backend-design.md`).

## Global Constraints

All commands run from `backend/` via `uv run` unless stated. Paths are relative to `backend/`.

- No schema change (`alembic revision --autogenerate` yields an empty migration); no API change (`make api-types` from repo root leaves `backend/openapi.json` and `frontend/src/api/generated.ts` unchanged). RPC names, request/response shapes and error codes unchanged.
- Baseline before this plan: backend 129 passed, frontend 32 passed. Existing endpoint tests keep asserting the same behavior; only handler-test `commits == 1` assertions go away.
- `ruff check`, `ruff format --check`, `mypy app tests`, `lint-imports` clean after every task.
- Every session-using dependency takes `SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]`; never a bare `Depends(get_session)` (mixed scopes give separate sessions, and `scope="request"` commits after the response is sent).
- Apis and units of work never call `commit()`. Api methods may `flush()` (so a following insert sees the row); they take/return plain data types only (no session, entity or repository in a signature).
- Public api types and `Protocol`s are framework-free (no FastAPI, SQLAlchemy, Pydantic); only an api's `dependencies.py` may touch them.
- Other modules import only `app.modules.<m>.api`. Top-level `tests/*` helpers and `app.bootstrap` are exempt; `tests/factories.py` may build entities of any module.
- Handlers/ports stay framework-free; slices never import other slices; SQLAlchemy 2.0 `select()` style only; no SQLite.
- Do NOT commit or open PRs unless the user says so (CLAUDE.md). Each task ends in a green-suite checkpoint, not a commit.

## Review Focus

1. **Commit failure must be an error, not a 200:** a duplicate email detected only at commit returns the 409 `email_taken` envelope (this is what `scope="function"` buys); test in Task 1.
2. **Flush-time conflict inside a handler** (registration whose credential email is held by a different user's credential) returns `email_taken` and leaves no `users` row; test in Task 3.
3. **Raise after write rolls back everything** (handler adds a row then raises a `DomainError`): nothing persisted; test in Task 1.
4. **One session across apis in a request:** `get_users_api`, `get_auth_api` and the registration unit of work share one session, so register is one transaction; test in Task 3.
5. **Boundary loopholes:** a non-`api` cross-module import in any form (`from app.modules.users.persistence import repository`, `import app.modules.users.domain.user`, relative-looking paths) fails the architecture test and import-linter; test in Task 4.

---

### Task 1: Request-scoped commit in `get_session`

**Files:**
- Modify: `app/persistence/session.py`, `app/persistence/unit_of_work.py`, `app/persistence/errors.py` (no logic change), every module `persistence/unit_of_work.py` (`get_uow` uses `SessionDep`), every slice `handler.py`/`ports.py` that calls or declares `commit()`, their `tests/` (drop `commits` fakes/assertions; explicit commits in DB tests), `app/modules/auth/features/refresh/tests/test_concurrency.py`
- Test: `app/modules/users/persistence/tests/test_session.py` (extend)

**Interfaces:**
- Produces: `app.persistence.session.commit_session(session: AsyncSession) -> None` (commit; on `StaleDataError`/`IntegrityError` roll back and raise `translate(exc)` if it differs, else re-raise).
- Produces: `app.persistence.session.get_session() -> AsyncGenerator[AsyncSession]`: yields a session; after a normal return calls `commit_session`; on any exception rolls back, and re-raises `IntegrityError`/`StaleDataError` raised during the request as their translated domain error (so flush-time conflicts get the same envelope).
- Produces: `app.persistence.session.SessionDep` (the `Annotated` alias above).
- Produces: `BaseSqlUnitOfWork(session)` with only `session` and `flush()` (no `commit`, no `rollback`).

- [ ] **Step 1: Write failing tests** in `users/persistence/tests/test_session.py`, each building a throwaway `FastAPI()` with `register_error_handlers(app)` and a route taking `session: SessionDep`: `test_endpoint_persists_without_explicit_commit` (adds a `User`, returns; a fresh session finds it); `test_commit_conflict_returns_error_envelope_not_200` (adds two users with the same email in one request; response is 409 with `{"ok": false, "error": "email_taken", ...}`); `test_flush_time_conflict_returns_error_envelope` (same, but the route calls `await session.flush()` itself); `test_exception_after_write_rolls_back` (adds a user then raises `DomainValidationError`; response 409 and a fresh session finds no user).
- [ ] **Step 2: Run** `uv run pytest app/modules/users/persistence/tests/test_session.py -v`. Expected: FAIL (`SessionDep`/`commit_session` missing).
- [ ] **Step 3: Implement** the Interfaces. Replace `get_uow` parameters `session: AsyncSession = Depends(get_session)` with `session: SessionDep` in all four modules. Delete `await uow.commit()` from all handlers and `commit` from all ports/`Fake*` UoWs; drop `commits` assertions from handler tests. DB-test helpers that created rows now call `await commit_session(uow.session)`; tests asserting commit-time `email_taken`/version-conflict call `commit_session` too. `test_concurrency.py` calls `await commit_session(session)` after each handler call.
- [ ] **Step 4: Run** `uv run pytest -q` plus the lint/type commands. Expected: all pass; `make backend-test` count >= 129 (new tests added, `commits` assertions removed).
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 2: `users/api` and auth consuming it

**Files:**
- Create: `app/modules/users/api/{__init__.py,types.py,protocol.py,dependencies.py}`, `app/modules/users/api/tests/{__init__.py,test_api.py}`, `tests/db.py`
- Modify: `app/modules/auth/persistence/unit_of_work.py`, `app/modules/auth/features/{login,refresh}/{ports.py,handler.py,endpoint.py}` and their tests, auth persistence tests (insert users via `tests/db.py`), `tests/test_ports_satisfied.py`

**Interfaces:**
- Produces: `app.modules.users.api.types.UserInfo` — `@dataclass(frozen=True)` with `id: uuid.UUID`, `email: str`, `full_name: str`, `is_active: bool`.
- Produces: `app.modules.users.api.protocol.UsersApi` (`Protocol`): `async get(user_id: uuid.UUID) -> UserInfo | None`, `async get_by_email(email: str) -> UserInfo | None`, `async create(email: str, full_name: str) -> UserInfo` (adds and flushes; email already normalized by the caller via `Email.parse`).
- Produces: `app.modules.users.api.dependencies.SqlUsersApi(session)` and `get_users_api(session: SessionDep) -> UsersApi`; `app.modules.users.api` re-exports `UserInfo`, `UsersApi`, `get_users_api`.
- Produces: `tests.db.insert_user(session: AsyncSession, **overrides: object) -> User` (adds `make_user(...)`, flushes; test-only).
- Consumes: Task 1's `SessionDep`.
- Changes: `AuthSqlUnitOfWork(session, users: UsersApi)` — `users` attribute is the api (no users repository); `get_uow(session: SessionDep, users: UsersApi = Depends(get_users_api))`. Login/refresh slice ports declare `UsersPort.get(user_id) -> UserInfo | None`; `LoginResult.user` is a `UserInfo`.

- [ ] **Step 1: Write failing tests** in `users/api/tests/test_api.py` (db): `test_get_and_get_by_email_return_user_info` (inserted user comes back as `UserInfo`, `not isinstance(result, User)`); `test_get_missing_returns_none`; `test_create_returns_info_and_flushes_without_commit` (after `create`, `session.get(User, id)` sees it in the same session but a fresh session does not until `commit_session`); `test_user_info_is_frozen` (assigning an attribute raises `FrozenInstanceError`).
- [ ] **Step 2: Run** `uv run pytest app/modules/users/api -v`. Expected: FAIL (package missing).
- [ ] **Step 3: Implement** Interfaces; `SqlUsersApi` wraps `SqlUserRepository` and maps entity -> `UserInfo` in one private helper. Rewire auth: handlers use `UserInfo` (`user.is_active`, `user.id`), endpoints build `UserOut` from the same attribute names, fakes in handler tests return `UserInfo`. Add login/refresh `UsersPort` lines to `tests/test_ports_satisfied.py` as needed (mypy proves `AuthSqlUnitOfWork` satisfies the ports).
- [ ] **Step 4: Run** `uv run pytest -q` plus lint/type commands. Expected: all pass; `make api-types` shows no diff.
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 3: `auth/api` and registration through apis

**Files:**
- Create: `app/modules/auth/api/{__init__.py,types.py?,protocol.py,dependencies.py}` (no `types.py` if no data type is needed), `app/modules/auth/api/tests/{__init__.py,test_api.py}`
- Modify: `app/modules/registration/persistence/unit_of_work.py`, `app/modules/registration/features/register/{ports.py,handler.py,endpoint.py}` and tests, `app/modules/registration/persistence/tests/test_unit_of_work.py` (rewrite as the atomicity test below), `tests/test_ports_satisfied.py`

**Interfaces:**
- Produces: `app.modules.auth.api.protocol.AuthApi` (`Protocol`): `async create_password_credential(user_id: uuid.UUID, email: str, password: str) -> None` (auth hashes the plain password with `hash_password`, adds a `PasswordCredential`, flushes; no commit).
- Produces: `SqlAuthApi(session)` and `get_auth_api(session: SessionDep) -> AuthApi` in `app/modules/auth/api/dependencies.py`; re-exported from `app.modules.auth.api`.
- Consumes: `UsersApi`, `get_users_api` (Task 2).
- Changes: `RegistrationSqlUnitOfWork(users: UsersApi, auth: AuthApi)` (no session, no repositories); `get_uow(users=Depends(get_users_api), auth=Depends(get_auth_api))`. Register port: `users.get_by_email`, `users.create`, `auth.create_password_credential`. Handler: `user = await uow.users.create(email.value, cmd.full_name)` then `await uow.auth.create_password_credential(user.id, email.value, cmd.password)`; returns `UserInfo`; no `flush()`/`commit()`.

- [ ] **Step 1: Write failing tests:** `auth/api/tests/test_api.py` (db): `test_create_password_credential_stores_argon2_hash_and_flushes` (row visible in same session, hash starts with `$argon2`, not visible from a fresh session before `commit_session`); `test_apis_in_one_request_share_one_session` (throwaway route depending on `get_users_api` and `get_auth_api` asserts `a._session is b._session`). In `registration/persistence/tests/test_unit_of_work.py` replace the old test with two db endpoint tests via `db_client`: `test_register_conflict_on_credential_email_rolls_back_user` (insert a credential with email X belonging to a different user whose `users.email` differs, then `auth.register` with X: response 409 `email_taken` and no `users` row with email X) and `test_register_then_login_round_trip` (register persists user and credential; `auth.login` with the same credentials succeeds).
- [ ] **Step 2: Run** `uv run pytest app/modules/auth/api app/modules/registration -v`. Expected: FAIL.
- [ ] **Step 3: Implement** Interfaces; register handler tests' fakes become fake `UsersApi`/`AuthApi` recording calls (assert the user is created before the credential and the credential receives the plain password, hash assertion lives in the auth api test).
- [ ] **Step 4: Run** `uv run pytest -q` plus lint/type commands. Expected: all pass; no `uow.flush()`/`commit()` remains in any handler (`grep -rn "commit()\|flush()" app/modules/*/features` empty).
- [ ] **Step 5: Checkpoint** `git status`; no commit.

---

### Task 4: Enforce api-only imports; docs; final verification

**Files:**
- Modify: `.importlinter`, `tests/test_architecture.py`, `tests/test_wiring.py` (if the coverage helper needs `api`), `CLAUDE.md`

**Interfaces:**
- Produces: `tests/test_architecture.py::find_violations(modules_root: Path) -> list[str]` now also reports any file under `<module>/` (not only `features/`) that imports `app.modules.<other>.<x>` with `<other> != <module>` and `<x> != "api"`.

- [ ] **Step 1: Write failing tests** (tmp-tree style) in `tests/test_architecture.py`: `test_detects_cross_module_persistence_import` (`auth/features/login/handler.py` importing `app.modules.users.persistence.repository`), `test_detects_cross_module_domain_import_statement` (`import app.modules.users.domain.user`), `test_detects_from_package_import_of_private_subpackage` (`from app.modules.users import persistence`), `test_allows_cross_module_api_import` (`from app.modules.users.api import UsersApi`, `from app.modules.users.api.types import UserInfo`), `test_allows_own_module_internals`. Update the existing test that expects a lower module's `persistence` to be allowed so it now expects a violation.
- [ ] **Step 2: Run** `uv run pytest tests/test_architecture.py -v`. Expected: FAIL on the new/updated tests.
- [ ] **Step 3: Implement** `find_violations` and rewrite `.importlinter`: per-module contracts (`users-internals-private`, `auth-internals-private`, `registration-internals-private`, `health-internals-private`) of type `forbidden`, each forbidding every other module from importing that module's `domain`, `features` and `persistence`; a contract that `app.modules.*.api.types` and `app.modules.*.api.protocol` (list each real module explicitly) are framework-free (forbid fastapi, sqlalchemy, pydantic, `app.persistence`, every `app.modules.*.persistence`); keep `module-layers`, `health` independence, `domain-is-pure`, `persistence-isolated`, `pure-handlers-and-ports`. Update `CLAUDE.md`: module `api/` rule, `SessionDep`/commit-in-`get_session` with the `scope="function"` reason, "apis never commit", the write-then-reject rule (return a result, the endpoint maps it to the error), updated new-slice and new-module checklists.
- [ ] **Step 4: Verify the rules bite:** add `from app.modules.users.persistence.repository import SqlUserRepository  # noqa` to `app/modules/auth/features/login/handler.py`; `uv run lint-imports` and `uv run pytest tests/test_architecture.py::test_real_tree_has_no_violations` must both FAIL; revert. Add `from sqlalchemy import select  # noqa` to `app/modules/users/api/types.py`; `uv run lint-imports` must FAIL; revert.
- [ ] **Step 5: Final verification:** `uv run pytest -q` (all pass); `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports` (clean); from repo root `make db-reset`, then `cd backend && uv run alembic revision --autogenerate -m check --rev-id 9999` produces only `pass` bodies (delete that file); `make api-types && git diff --stat backend/openapi.json frontend/src/api/generated.ts` empty; `make frontend-test` 32 pass; `grep -rn "app.modules.users.\(domain\|persistence\|features\)" app/modules/auth app/modules/registration app/modules/health` shows nothing.
- [ ] **Step 6: Checkpoint** `git status`; report results; no commit.
