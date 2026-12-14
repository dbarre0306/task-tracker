# Task Tracker backend

FastAPI + SQLAlchemy 2.0 (async, asyncpg) on PostgreSQL, managed with [uv](https://docs.astral.sh/uv/).
A modular monolith: vertical slices inside modules, hexagonal database access, a Slack-style RPC
API, and a separate read side for joins.

- [Quick start](#quick-start)
- [Architecture](#architecture)
- [Domain-Driven Design: aggregates reference each other by id](#domain-driven-design-aggregates-reference-each-other-by-id)
- [RPC conventions](#rpc-conventions)
- [Concurrency control](#concurrency-control)
- [Checklists](#checklists)
- [Testing](#testing)

## Quick start

Postgres runs in Docker (`docker compose up -d db` from the repo root creates `tracker`,
`tracker_test` and `tracker_dev`). Always go through uv, never pip.

```sh
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload            # http://localhost:8000/docs
uv run python -m app.modules.webhooks.features.deliver_webhooks   # the webhook worker
```

| Task                         | Command                                                                                           |
| ---------------------------- | ------------------------------------------------------------------------------------------------- |
| All tests (Postgres running) | `uv run pytest`                                                                                   |
| Tests without Postgres       | `uv run pytest -m "not db"`                                                                       |
| One test                     | `uv run pytest path/to/test_file.py::test_name`                                                   |
| Lint, types, architecture    | `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports` |
| New migration                | `uv run alembic revision --autogenerate -m "..." --rev-id NNNN`                                   |
| OpenAPI for the frontend     | `make api-types` (repo root): exports `openapi.json`, regenerates `frontend/src/api/generated.ts` |

Settings come from the environment (`.env`): `DATABASE_URL`, `TEST_DATABASE_URL`, `JWT_SECRET`,
`JWT_ACCESS_TTL_MINUTES`, `JWT_REFRESH_TTL_DAYS`, `TRUST_FORWARDED_FOR`, `COOKIE_SECURE`,
`LOG_LEVEL`, and for webhooks `WEBHOOK_RETRY_DELAYS` and `WEBHOOK_ALLOWED_HOSTS` (demo only).

## Architecture

### Modules

```
app/
  main.py, routers.py, bootstrap.py      app assembly: routers, ORM mappers
  modules/<module>/
    domain/        entities, value types, rules, repository protocols   (pure Python)
    features/      one folder per use case (a "slice")
    persistence/   tables.py, mappers.py, Sql* repositories             (SQLAlchemy)
    shared/        the module's own DTOs, re-exported by its local endpoints
  queries/<area>/<slice>/   read side: one folder per cross-module read
  persistence/     shared plumbing: metadata, session, UnitOfWork, authorization, keyset paging
  shared/          pure domain errors and permissions, HTTP envelope and RPC helpers
```

Modules are layered, lowest first; a module may call only modules below it:

```
workspaces < users < auth, audit < webhooks < teams < projects, tags < tasks < comments, registration
health (independent)
```

Modules are encapsulated. Another module may import only a feature's `local_endpoint.py` (a plain
async function taking the caller's unit of work), never a module's `domain`, `persistence` or other
feature files. `.importlinter` and `tests/architecture/` enforce the layers and the walls, so a
wrong import fails CI rather than review.

### A slice

One RPC method is one folder, for example `app/modules/tasks/features/create_task/`:

| File                | Holds                                                                        |
| ------------------- | ---------------------------------------------------------------------------- |
| `rpc_endpoint.py`   | the FastAPI function: parse the request, build the command, call the handler |
| `schemas.py`        | Pydantic request (`RpcRequest`) and response (`OkResponse`) models           |
| `handler.py`        | `async def handle(cmd, actor, uow)`: the use case, framework-free            |
| `unit_of_work.py`   | the slice's unit of work: only the repositories and local endpoints it needs |
| `events.py`         | webhook event names and payloads (writing slices)                            |
| `local_endpoint.py` | only if another module calls this feature                                    |
| `tests/`            | handler tests with fakes, endpoint tests against Postgres                    |

Handlers import no FastAPI, SQLAlchemy, Pydantic or `persistence` package. They talk to the
database only through the slice's unit of work, whose properties are typed with the module's
repository **protocols** (`domain/repositories.py`). Only `unit_of_work.py` names the `Sql*`
classes that satisfy them. That is the hexagon: the handler depends on ports it declares, and
the unit of work plugs SQL adapters (or, in tests, in-memory fakes) into them.

```mermaid
flowchart LR
    client([HTTP client]) -->|POST /api/tasks.create| ep

    subgraph slice["tasks/features/create_task"]
        ep["rpc_endpoint.py<br/>tasks_create()"] -->|"CreateTask, actor, uow"| h["handler.py<br/>handle()"]
        h -->|"uow.tasks: TaskRepository<br/>uow.allocate_task_number()<br/>uow.authorize()"| uow["unit_of_work.py<br/>CreateTaskUnitOfWork"]
    end

    subgraph port["tasks/domain/repositories.py"]
        proto["TaskRepository<br/>(Protocol)"]
    end

    uow -. "typed as" .-> proto
    uow -->|"repo(SqlTaskRepository)"| sql["tasks/persistence<br/>SqlTaskRepository"]
    sql -. "satisfies" .-> proto
    uow -->|"uow.derive()"| le["projects/.../allocate_task_number<br/>local_endpoint.py"]
    sql --> sess[("AsyncSession<br/>one per request")]
    le --> sess
    sess -->|"commit / rollback"| gs["get_session<br/>(SessionDep)"]

    fake["tests: fake_uow(CreateTaskUnitOfWork,<br/>tasks=FakeTasks())"] -. "replaces" .-> sql
```

- **One request, one transaction.** The endpoint gets the session through `SessionDep`
  (`Depends(get_session, scope="function")`), which commits when the endpoint returns and rolls
  back on any exception, translating constraint and version conflicts into domain errors.
  Handlers, units of work and local endpoints never commit (they may `flush()`).
- **The unit of work** (`app/persistence/unit_of_work.py`) hides the session, builds each
  repository lazily on first use, and `derive(OtherUnitOfWork)` hands a local endpoint its own
  unit of work on the same session, so a cross-module call joins the caller's transaction.
- **Authorization lives in the handler.** A team-scoped slice's unit of work extends
  `AuthUnitOfWork`; the handler's first step is `await uow.authorize(actor, Action.X, team_id=...)`.
  A resource in a team the caller is not in raises the same `NotFound` as a missing one, so ids
  don't leak existence.
- **Writes audit and notify themselves.** A writing slice records its audit entry and queues its
  webhook deliveries (the outbox) through local endpoints, in the same transaction as the change.

### Read side

Reads that join several modules live in `app/queries/<area>/<slice>/` (`tasks.list`,
`tasks.board`, `dashboard.get`, `audit.list`, ...). The handler authorizes and calls a query
protocol; `query.py` holds the SQL (Core selects over any module's tables) and is tested against
Postgres. The read side only reads, nothing in `app/modules` imports it, and its slices share no
code, so changing one read cannot affect another. A Core select skips the ORM soft-delete
filter, so every query filters `deleted_at IS NULL` itself (a test checks it).

## Domain-Driven Design: aggregates reference each other by id

Every mapped entity is the **root of its own aggregate**: `Workspace`, `User`,
`PasswordCredential`, `RefreshToken`, `Team`, `Membership`, `Project`, `Task`, `Tag`, `Comment`,
`Webhook`, `WebhookDelivery`, `AuditEntry`. Entities are plain Python classes in each module's
`domain/`, mapped imperatively onto tables in `persistence/mappers.py`, so domain code never
imports SQLAlchemy yet still gets the identity map and `version_id_col`.

**A root never holds another root, only its id.** Foreign keys surface on the entity as plain
UUIDs (`Task.project_id`, `Task.assignee_id`, `Membership.user_id`, `Comment.task_id`), never as
the related object, and no mapper declares a `relationship()`. In practice:

- **No traversal.** To use a related aggregate, the handler loads it by id through its own
  repository or, across modules, a local endpoint (`uow.find_project(task.project_id)`), getting a
  frozen DTO back rather than another module's entity. There is no lazy loading across
  aggregates, no eager-load surprises and no cascades in the ORM.
- **Links are ids.** A task's tags are rows of `task_tags` owned by the `tasks` module and read
  and written as ids (`TaskRepository.tag_ids` / `replace_tags`), never a collection of `Tag`
  objects. The tag ids are checked through the `tags` module's `find_tags` local endpoint.
- **One aggregate's invariants per save.** A rule that spans aggregates (a WIP limit needs a
  membership and a count of tasks) is coordinated by the handler, which loads each root, passes
  plain values between them, and takes locks in the global order below.
- **Modules stay walled off.** Because no entity points at another module's entity, a module's
  domain can change without touching the others, which is what lets `.importlinter` forbid
  cross-module domain imports at all.

`tests/architecture/test_aggregates.py` maps every entity and fails if any mapper has a
relationship. If a child object without identity of its own ever appears (a value object owned by
one root), it may be mapped inside that root; today none exists.

## RPC conventions

The API follows the Slack Web API style: every method is `/api/<family>.<method>`.

- **One verb per method.** Reads are `GET` with arguments in the query string and never a request
  body; writes are `POST` with a JSON body. The other verb is a 405, not an alias.
- **GET limits.** Arguments are scalars or lists of at most 50 items (repeated keys,
  `tags=a&tags=b`), the URL stays under about 2,000 characters, and pagination cursors are opaque
  and short. A read that needs more would be a `POST`, listed as an exception (none yet).
- **Envelope.** Success is `{"ok": true, ...named fields}`. Failure is
  `{"ok": false, "error": "<stable code>", "message": "...", "details": {...}}` with a real HTTP
  status: 400 `invalid_json`, 401 `not_authed`/`invalid_auth`/`token_expired`, 403
  `permission_denied`, 404 `not_found`/`unknown_method`, 405, 409 conflicts
  (`task_version_conflict`, `wip_limit_exceeded`, `last_owner`, ...), 422 `invalid_arguments`,
  429 `ratelimited`.
- **Strict requests.** Request models extend `RpcRequest`, which forbids unknown fields; responses
  extend `OkResponse`.
- **Registration.** Only through `rpc_get(router, "tasks.list", response_model=...)` or
  `rpc_post(router, "tasks.create", response_model=...)` from `app/shared/http/rpc.py`, never a raw
  `@router.get/post`. The `operationId` is the method in lowerCamel without the dot
  (`tasksCreate`), which names the generated frontend hooks.
- **Errors are raised, not returned.** Handlers raise domain exceptions
  (`app/shared/domain/errors.py`, each with a stable `code`); `app/shared/http/errors.py` maps
  them to the envelope.
- **Pagination.** Keyset, not offset: `limit` plus an opaque `cursor`, with
  `response_metadata.next_cursor` while there is more.
- Only `/healthz` and `/readyz` are plain `GET`s outside `/api`. The catch-all `/api/{path}` router
  (404 `unknown_method`, 405) is included last.

## Concurrency control

Several people edit the same board at once, so each kind of conflict gets the cheapest tool that
is still correct. Every lock is taken inside a repository method whose name says so (`lock`,
`lock_columns`, `claim_due`), and lasts until the request's transaction ends.

| Where                                                                  | Strategy                                                                                                                | Why                                                                                                                                                                                                                  |
| ---------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tasks.update`, `tasks.setTags`                                        | **Optimistic**: `version_id_col` on `tasks`; the client sends the `version` it read                                     | Edits rarely collide and a person is in the loop. A stale edit is refused with 409 `task_version_conflict` instead of silently overwriting; the UI shows what changed and lets the user keep theirs or save over it. |
| `tasks.create`                                                         | **Pessimistic**: lock the project row (`FOR UPDATE`), take `next_task_number`                                           | Keys must be gap-free and unique per project (`API-1`, `API-2`, ...); twenty concurrent creates get exactly 1 to 20.                                                                                                 |
| `tasks.move`                                                           | **Pessimistic**: project, then the task, then both columns (`FOR UPDATE OF tasks`, rows in id order), renumbered 0..n-1 | Board positions are a dense order per column; two drags into one column must not produce duplicate or missing positions. Neighbours shift with a Core `UPDATE` that leaves their version alone.                      |
| WIP limits (`tasks.move`, status or assignee change in `tasks.update`) | **Pessimistic**: lock the assignee's membership row, then count their in-progress tasks                                 | Check-then-act: without the lock, five simultaneous moves for someone at 2 of 3 would all see 2 and all pass. With it, exactly one does.                                                                             |
| `teams.changeMemberRole`, `teams.removeMember`                         | **Pessimistic**: lock the team's owner memberships                                                                      | Two owners demoting each other at once must not leave a team with no owner (`last_owner`).                                                                                                                           |
| `tags.create`                                                          | **Pessimistic**: lock the team, then count                                                                              | Caps a team at 10 tags under concurrent creates.                                                                                                                                                                     |
| `tasks.setTags` vs `tags.delete`                                       | **Shared lock** (`FOR SHARE`) on the tags being linked                                                                  | A tag can't be deleted between the check and the insert, which would leave a dangling link; concurrent taggers don't block each other.                                                                               |
| `users.create`                                                         | **Pessimistic**: lock the workspace                                                                                     | Caps a workspace at 50 people and numbers a taken address (`jsmith2@...`) without duplicates.                                                                                                                        |
| `auth.refresh`                                                         | **Pessimistic**: the refresh token row                                                                                  | A token is rotated once; a parallel replay finds it used.                                                                                                                                                            |
| Webhook worker                                                         | **`FOR UPDATE SKIP LOCKED`** on due deliveries, then a 2-minute lease                                                   | Several workers drain the outbox without waiting on or double-sending each other's rows; a crashed worker's rows come back when the lease runs out (at-least-once).                                                  |

**Lock order.** Every request takes locks in one global order, so two requests can wait on each
other only briefly, never in a cycle (deadlock):

```
workspace  ->  team  ->  project  ->  membership  ->  tasks (by id)
```

Rules that follow from it: `tasks.move` locks the project even when only moving within a column,
so a column's row locks can't hold back a task about to join it; any status or assignee change in
`tasks.update` takes the project lock before the membership, so the WIP check is always in order;
a handler that needs a lower lock after a higher one is a bug.

**Writes that must survive a refusal.** Any exception rolls the whole request back, so a write
that must persist even when the request fails is returned to the endpoint as a result and turned
into the error there, not raised from the handler.

## Checklists

### Adding an RPC method (a slice)

1. Create `app/modules/<module>/features/<slice>/` with `schemas.py`, `handler.py`,
   `unit_of_work.py`, `rpc_endpoint.py`, `tests/` (and `events.py` if it writes).
2. `schemas.py`: request extends `RpcRequest`, response extends `OkResponse` with named fields;
   `GET` arguments are scalars or lists of at most 50.
3. `unit_of_work.py`: subclass `UnitOfWork` (or `AuthUnitOfWork` for team-scoped methods), expose
   each repository as a property typed with its protocol (`return self.repo(SqlTaskRepository)`),
   wrap any other module's local endpoint as a method, and end with
   `get_uow = uow_dependency(<Feature>UnitOfWork)`.
4. `handler.py`: `async def handle(cmd, actor, uow)`. Authorize first, raise domain errors, record
   the audit entry and enqueue webhook events through the unit of work. No commit.
5. `rpc_endpoint.py`: `@rpc_get` or `@rpc_post`, `uow: <Feature>UnitOfWork = Depends(get_uow)`.
6. Add the router to the module's `routers.py` (`tests/architecture/test_wiring.py` fails if you
   forget).
7. Tests: a handler test with `fake_uow(<Feature>UnitOfWork, tasks=FakeTasks())` first, then an
   endpoint test with `db_client` (`@pytest.mark.db`).
8. `make api-types` and commit the regenerated `frontend/src/api/generated.ts` (CI checks drift).
9. A cross-module read with joins goes in `app/queries/<area>/<slice>/` instead, listed in
   `app/queries/routers.py`.

### Adding a repository method

1. Add the method to the protocol in `app/modules/<module>/domain/repositories.py`, named for its
   intent (`lock_columns`, `count_in_progress`), not generic CRUD.
2. Implement it on the `Sql*` class in `persistence/` with SQLAlchemy 2.0 `select()`. Locks
   (`with_for_update`) go here and nowhere else; say which lock it takes in the docstring and keep
   the lock order.
3. Add it to the in-memory fake used by the handler tests.
4. Add a repository test in `persistence/tests/` (`@pytest.mark.db`) against Postgres. Never
   SQLite: it ignores `FOR UPDATE`.

### Adding a module

Name it and its `domain`/`features`/`persistence` packages in `.importlinter` (its
`<module>-internals-private` contract and its place in `module-layers`), import its
`persistence/tables.py` in `migrations/env.py`, add its `start_mappers()` to `app/bootstrap.py`,
and its routers to `app/routers.py`. The architecture and wiring tests fail if one is missing.

## Testing

- `tests/conftest.py` points `DATABASE_URL` at `TEST_DATABASE_URL`, and `alembic upgrade head`
  runs once per session, so migrations are tested too.
- Handler tests use small in-memory fakes behind the real unit of work (`tests/helpers/uow.py`);
  authorization is stubbed with `tests/helpers/authz.py`.
- DB tests use the `db_client` fixture and create accounts with
  `tests/helpers/http.py::create_account` (never `auth.register`, which adds sample teams).
- Concurrency tests run real parallel requests against Postgres: twenty creates get keys 1 to 20,
  five moves past a WIP limit let one through, two
  concurrent edits from one version have one winner, two worker claims never share a row.
- `tests/architecture/`: module layers and walls, wiring, read-side rules, and the aggregate rule.
