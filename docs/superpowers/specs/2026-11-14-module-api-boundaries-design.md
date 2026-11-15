# Strict module boundaries: `api/` packages and request-scoped commit

Follows `2026-11-14-modularize-backend-design.md` (modules already exist and are layered
`registration -> auth -> users`, `health` independent).

## Intent

Today a module may import a lower module's `domain` and `persistence`. `auth` reads `User` entities
through users' repository, and `registration` writes users through it. That is a shared database
with extra steps: any change to `users` internals can break `auth`.

Make module boundaries strict. A module exposes a small public `api/` package; every other module
may import **only** that. If `auth` needs user data it calls the users api, not users' repository.
At the same time, move commit/rollback out of handlers and units of work into the request's session
dependency, so a request is one transaction by construction and no module (or api) ever commits.

## Goals

- `app/modules/<m>/api/` is the only importable surface of a module for other modules.
- Cross-module calls go through api objects that take and return plain data types. No ORM
  entities, no sessions, no repositories cross a module boundary.
- One request = one transaction, committed by the session dependency when the endpoint returns
  normally, rolled back on any exception. Handlers and units of work no longer call `commit()`.
- The rules are enforced by tooling (import-linter plus the AST architecture test), not convention.
- No schema change, no HTTP/RPC behavior change, no new endpoints.

## Non-goals

- No new features. No change to RPC names, request/response shapes or error codes.
- Not splitting the database per module; `password_credentials.user_id` stays a foreign key column.
- Not introducing events/outbox or independent per-module transactions.

## Anti-goals

- An api that leaks internals (ORM entities, `AsyncSession`, repositories) or grows into a mirror
  of the module's persistence layer. Expose only what a caller needs today.
- A request that returns 200 and then loses its write (commit running after the response is sent).
- Silent data loss from a handler that forgot to commit (the failure mode being removed).

## Module api design

Each module that other modules call gets an `api/` package:

- **Data types:** small frozen dataclasses, e.g. `UserInfo(id, email, full_name, is_active)`.
- **Interface:** a framework-free `Protocol` (e.g. `UsersApi`) whose methods take and return only
  data types and primitives. A session never appears in a signature.
- **Dependency:** a FastAPI dependency (e.g. `get_users_api`) that builds the real implementation
  over the request's shared session. Implementations may import their own module's persistence.
- Public types and the protocol are framework-free (no FastAPI/SQLAlchemy/Pydantic). The
  dependency/implementation file is the only part of `api/` allowed to touch them.
- Api methods never commit. They may `flush()` when they must make a row visible/ordered for a
  caller's next insert (e.g. creating a user before its credential).

Modules and their apis (initial, minimal):

- `users/api`: `get(user_id) -> UserInfo | None`, `get_by_email(email) -> UserInfo | None`,
  `create(email, full_name) -> UserInfo` (adds and flushes; no commit).
- `auth/api`: `create_password_credential(user_id, email, password) -> None`: auth owns
  hashing, so the caller passes the plain password and auth hashes it (flushes; no commit).
- `registration` and `health` expose no api (nothing calls them).

Consumers:

- `auth`'s slices (login, refresh, logout) use users only through `UsersApi` returning `UserInfo`;
  `AuthSqlUnitOfWork` no longer builds users' repository. It exposes a `users: UsersApi` attribute
  populated by `get_uow` from `get_users_api`, so slice ports keep their current shape.
  Slice ports and handlers may import `app.modules.users.api` types (allowed, framework-free).
- `registration`'s unit of work exposes `users: UsersApi` and an auth api attribute; the register
  handler creates the user, then the credential, with no explicit `flush()` or `commit()` call.
- `me` (in `users`) keeps using users' own persistence directly.

## Transactions

- `app/persistence/session.py` defines `get_session` and one shared alias
  `SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]`. Every module
  dependency uses `SessionDep` (mixing scopes would produce separate sessions).
- `scope="function"` is required: with the default `scope="request"`, FastAPI (>= 0.121) runs the
  cleanup after the response is sent, so a failing commit would reach the client as a 200 with a
  lost write. `scope="function"` runs it right after the endpoint returns and before the response
  is sent, so a failed commit becomes a normal error response.
- `get_session`: `commit()` when the endpoint returned normally; `rollback()` on any exception.
  The `IntegrityError`/`StaleDataError` -> domain error translation (`app/persistence/errors.py`
  `translate`) moves here, and must also apply to such errors raised earlier in the request (e.g. a
  flush inside an api call), so the client still gets the same error envelope (`email_taken`,
  version conflict). If an exception raised from dependency cleanup is not routed through the app's
  exception handlers, register app-level handlers for these two exception types instead. Those
  handlers must delegate to the existing mapping rather than build responses themselves: call
  `translate(exc)`; a resulting `DomainError` goes to the existing `_domain_error` handler (same
  status, envelope and middleware path), anything else to `_unhandled` (500). The session
  dependency still rolls back first. Either way the client-visible result is identical, and the
  new tests pin it.
- `BaseSqlUnitOfWork` loses `commit()` (and the explicit `rollback()`); it keeps `session` and,
  if still needed, `flush()`. Handlers drop their `await uow.commit()`; ports drop `commit()`.
- Rule for writes that must survive a rejection (e.g. failed-login counters, revoking a token
  family on replay): an error always rolls the whole request back, so such handlers return a result
  and the endpoint maps it to the error response instead of raising. Nothing needs this today;
  document it in CLAUDE.md.

## Enforcement

- import-linter: for every module X, all other modules are forbidden from importing
  `app.modules.X.domain`, `.features` and `.persistence` (only `.api` is allowed). Keep the
  `module-layers` contract (`registration -> auth -> users`, health independent) as a direction
  check on top.
- `tests/test_architecture.py` generalizes: besides slice independence, no file under
  `app/modules/<m>/` imports another module's package other than `api`. Tests under `app/modules`
  are held to the same rule except they may import top-level `tests.*` helpers and `app.bootstrap`.
  `tests/factories.py` (top level) is exempt and may build entities of any module.
- The api's public types/protocol are checked framework-free (import-linter or a test).
- Existing wiring tests (`.importlinter` names every module/subpackage, `env.py` imports every
  tables module) keep passing; the coverage test also names each `api` package.
- New-slice/new-module checklists in `CLAUDE.md` are updated (module api, `SessionDep`, no commit
  in handlers, write-then-reject rule).

## Constraints and how to verify

- No schema change: autogenerate yields an empty migration. No API change: `make api-types` shows
  no diff in `backend/openapi.json` / `frontend/src/api/generated.ts`.
- Behavior preserved: existing endpoint tests pass unchanged in what they assert. Handler tests
  lose their `commits == 1` assertions; persistence is instead proven by endpoint/DB tests
  (register then login works, refresh rotates, logout revokes, concurrency test still passes with
  an explicit commit in the test).
- New tests: a failing commit (or a flush-time unique violation such as a credential email held by
  a different user) returns the proper error envelope, not a 200, and leaves no partial rows;
  an endpoint that raises after writing leaves nothing persisted; a module importing another
  module's non-`api` code fails the linter/architecture test.
- `ruff`, `ruff format --check`, `mypy app tests`, `lint-imports`, backend and frontend suites pass.

## Decided by the builder (calls made, change if you disagree)

- Auth owns password hashing: `registration` passes the plain password to the auth api.
- Api methods flush but never commit; `uow.flush()` disappears from handlers.
- `UsersApi.get_by_email` is included although login uses credentials, because registration needs
  the duplicate-email check; remove it if the credential unique constraint is judged enough.
- File layout inside `api/` (types / protocol / dependencies) is the builder's choice, as long as
  the framework-free parts stay separable.

## Left to the builder

Exact import-linter contract syntax for "only `api` is importable", how translated errors reach
the exception handlers, and the order of the small steps (users api and auth consumers, then
registration, then the session/commit change, then enforcement).
