# CLAUDE.md

Monorepo: `backend/` (FastAPI + SQLAlchemy 2.0 async, managed with **uv**) and `frontend/` (React + TS, Vite, **pnpm**).

## Git workflow

Agents must never commit or create a PR unless explicitly instructed to. Never do either automatically (e.g. after finishing a task); leave changes uncommitted in the working tree.

## Code style

Keep every line of code and comments within **100 columns** so nothing wraps in the editor. This matches ruff (`line-length = 100`, `backend/pyproject.toml`) and Prettier (`printWidth: 100`, `frontend/.prettierrc`); the formatters enforce it for code, so write comments and docstrings to fit too (ruff doesn't wrap those). Run `uv run ruff format` / `pnpm format` rather than wrapping by hand.

Name what code means. A non-trivial condition or expression (a compound boolean, a business rule,
a filter or lookup that needs a moment to read) gets its own small function named for its intent,
e.g. `is_removing_last_owner(cmd, owners)`, instead of living inline in a handler or endpoint.

## Commands

Postgres must be running for DB tests and the app: `docker compose up -d db` (creates `tracker`, `tracker_test` and `tracker_dev`). `make dev-up` starts the same container (it also hosts `tracker_dev` for the IDE debugger). Docker here is provided by OrbStack (`orbctl start`).

Top level: `make up|down|migrate|lint|backend-test|frontend-test|api-types`.

Webhook demo: `cp .env.example .env` (repo root; allows `webhook-receiver:8080`, retries every
5 s), `docker compose --profile demo up -d --build`, then follow the README's "Webhook demo".
The receiver (`tools/webhook-receiver/receiver.py`, stdlib only) is tested with
`uv run --directory backend python -m pytest ../tools/webhook-receiver -q`.

Backend (run from `backend/`, always via uv — never pip):

- `uv run uvicorn app.main:app --reload`
- `uv run pytest` · `uv run pytest -m "not db"` (no Postgres) · `uv run pytest -m db`
- Single test: `uv run pytest app/modules/health/features/readiness/tests/test_handler.py::test_ready_when_db_answers`
- `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports`
- `uv run alembic upgrade head` · `uv run alembic revision --autogenerate -m "..." --rev-id NNNN`
- `uv run python scripts/export_openapi.py` → `backend/openapi.json`

Frontend (from `frontend/`): `pnpm dev`, `pnpm test` (single file: `pnpm vitest run src/features/home/HomePage.test.tsx`), `pnpm lint`, `pnpm typecheck`, `pnpm build`, `pnpm api:generate`.

After any change to a backend `rpc_endpoint.py`/`schemas.py`: `make api-types` and commit the regenerated `frontend/src/api/generated.ts` (CI fails on drift). Never hand-edit `generated.ts`.

## Backend architecture

**RPC, Slack-style API.** Every method is `/api/<family>.<method>` and has exactly one HTTP verb, enforced strictly (the other verb is a 405, not an alias): read methods are `GET` with arguments (if any) in the query string, and **never a request body** (per the Slack Web API: "Don't send a request body with GET"); write methods are `POST` with all arguments in a JSON body. `GET` arguments are scalars or lists of at most 50 items (enforced in the request model, so overflow is a normal validation error rather than a proxy 4xx), the full URL stays under about 2,000 characters, and pagination cursors are opaque and short (under ~200 chars). A read that needs more is a `POST` and must be listed here as an exception (none yet). Responses are `{"ok": true, ...}` or `{"ok": false, "error", "message", "details"}` with real HTTP statuses. Only `/healthz` and `/readyz` are plain `GET`s. Register methods only via `rpc_get(router, "tasks.list", response_model=...)` (reads) or `rpc_post(router, "tasks.create", response_model=...)` (writes) from `app/shared/http/rpc.py` (never raw `@router.post/get`); request models extend `RpcRequest` (forbids unknown fields), responses extend `OkResponse`. `operationId` is the method name lowerCamel without the dot (`tasksCreate`) — the frontend hooks derive from it. Errors are raised as domain exceptions (`app/shared/domain/errors.py`, stable `code`) and mapped to the envelope in `app/shared/http/errors.py`. The catch-all `/api/{path}` router (404 `unknown_method` / 405) must be included last in `main.py`. Note: FastAPI 0.162 wraps included routers in `_IncludedRouter`, so `app.routes` can't be scanned for `APIRoute`s — use `app.openapi()` or the `REGISTERED_METHODS` set.

**Modules, vertical slices, hexagonal DB access only.** The backend is `app/modules/<module>/{domain,features,persistence}` (empty folders omitted). Modules, lowest first: `workspaces` < `users` < `auth`, `audit` < `webhooks` < `teams` < `projects`, `tags` < `tasks` < `comments`, `registration`, plus an independent `health` (see the `module-layers` contract in `.importlinter`). Modules are strictly encapsulated: another module may import **only** a feature's `local_endpoint.py` (never its `domain`, `persistence`, or any other file in `features`), and only from a *lower* module (e.g. `registration -> tasks -> projects`, or `projects -> teams -> audit`; `teams` uses only `users`, `audit` and `webhooks`, never `auth` or `registration`; `webhooks`
sits above `audit` because its management slices are audited); `.importlinter` (`layers` + per-module `forbidden` contracts) and `tests/architecture/test_architecture.py` enforce it. One RPC method = one slice folder `app/modules/<module>/features/<slice>/` with `rpc_endpoint.py`, `schemas.py`, `handler.py`, `local_endpoint.py` (only if other modules call it), `events.py` (if it writes), `tests/`. RPC names don't follow module names (`me` lives in `users`, `register` in `registration`, both still `auth.*`). Rules enforced by `.importlinter` and `tests/architecture/test_architecture.py`:

- Handlers are framework-free and persistence-free: they import no FastAPI, SQLAlchemy, Pydantic or `persistence` package. Each module declares one repository **protocol per repository** in `domain/repositories.py` (`UserRepository`, `PasswordCredentialRepository`, ...), implemented by `Sql*` classes in `persistence/` whose constructors take only `session`. Each feature has its own `features/<slice>/unit_of_work.py`: a subclass of the shared `UnitOfWork` (`app/persistence/unit_of_work.py`) exposing the repositories it needs as properties typed with the protocols (`return self.repo(SqlUserRepository)`), plus, only for slices with an `rpc_endpoint.py`, `get_uow = uow_dependency(<Feature>UnitOfWork)` (local-endpoint-only slices, called with the caller's unit of work via `uow.derive`, omit it). That file is the only place in a slice that names `Sql*` classes. `UnitOfWork` hides the session (only `flush()`), builds repositories lazily into its own cache, and has no commit/rollback; a handler is a module-level `async def handle(cmd, [actor,] uow)`, never a class (enforced by
  `tests/architecture`).
- Endpoints get the feature unit of work with `uow: <Feature>UnitOfWork = Depends(get_uow)` and pass it to the handler. Slices never import other slices; shared non-DB code goes to `app/shared/` only once a third slice needs it. A module's own shared types (e.g. `UserDTO` in `users/shared/dto.py`) live in `<module>/shared/`; other modules receive them only re-exported by a `local_endpoint.py`.
- Each module owns its tables (`persistence/tables.py`, declared on the one shared `metadata` in `app/persistence/metadata.py`), mappers (`start_mappers()`, wired together in `app/bootstrap.py`) and repositories. `app/persistence/` holds only shared plumbing (metadata, session, `UnitOfWork`, authorization, errors, keyset pagination, soft-delete listener). `app/shared/domain` is pure Python.
- **Cross-module calls via `local_endpoint.py`.** A feature another module needs gets `features/<slice>/local_endpoint.py` exposing a plain async function `(uow: UnitOfWork, ...args) -> DTO` (e.g. `users/features/get_user/local_endpoint.py::get_user`). The caller passes its own unit of work; the function calls `uow.derive(<Feature>UnitOfWork)` to get its own on the same session, so everything runs in the caller's one transaction. Local endpoints never commit or roll back (they may call `uow.flush()`). Inputs and outputs are primitives or frozen Pydantic DTOs, never entities. Handlers never import it: the calling slice's `unit_of_work.py` wraps it as a method (`async def get_user(self, user_id): return await get_user(self, user_id)`) and the handler calls `uow.get_user(...)` (a handler may import only the `*DTO` types for annotations), so tests fake it with `fake_uow(LoginUnitOfWork, get_user=fake)`. `.importlinter` (`*-internals-private`) and `tests/architecture/test_architecture.py` allow only `local_endpoint` imports across modules.
- **One request = one transaction, committed by `get_session`.** Inject the session only as `SessionDep` (`app/persistence/session.py`, `Depends(get_session, scope="function")`): it commits when the endpoint returns normally and rolls back on any exception, translating constraint/version conflicts into domain errors. `scope="function"` is required: with the default `scope="request"` cleanup runs *after* the response is sent, so a failing commit would be a 200 with a lost write. Handlers, units of work and local endpoints never call `commit()`; local endpoints may `flush()` so a following insert sees the row. Because any error rolls the whole request back, a write that must survive a rejection (none today; a failed-login counter would be one) must be returned as a result and mapped to the error by the endpoint, not raised from the handler.
- New module checklist: name it (and its `domain`/`features`/`persistence` packages) in `.importlinter` contracts (add its `<m>-internals-private` contract) and the `module-layers` order, and import its `persistence/tables.py` in `migrations/env.py`; `tests/architecture/test_architecture.py` and `tests/architecture/test_wiring.py` fail if either is forgotten.
- **DDD aggregates: roots hold ids, never other roots.** Every mapped entity is an aggregate
  root; a reference to another root is its id (`Task.project_id`), never the object, and no
  mapper declares a `relationship()` (`tests/architecture/test_aggregates.py`). Load a related
  root through its repository or a local endpoint; links are id rows (`TaskRepository.tag_ids`).
- `migrations/env.py` imports every module's `persistence/tables.py`; a new module's tables must be added there.
- New slice checklist: add its router to its module's `routers.py` (explicit list, no autodiscovery;
  only modules with HTTP slices have one). `app/routers.py` just concatenates the modules' lists, so
  it changes only for a new module; `tests/architecture/test_wiring.py` fails if a slice is unlisted.
- **Authorization lives in the handler, never the endpoint.** A team-scoped slice's unit of work
  extends `AuthUnitOfWork` and its handler's first step is
  `await uow.authorize(actor, Action.X, team_id=...)`, so the permission check sits with the rest of
  the rule and is testable with fakes. When the team id comes from a resource rather than the
  request, the handler looks the resource up first and raises the same `NotFound("team")`
  for a missing one as for one in a team the caller is not in, so ids don't leak existence (see
  `tasks.create`). All of authorization is one file, `app/persistence/authorization.py`:
  `SqlTeamRoles` reads the caller's role from the teams `memberships` table by name in raw SQL (the
  one exception to modules owning their tables, so `app/persistence` never imports `teams`; a DB
  test guards the names), `check_role` is the rule, and `AuthUnitOfWork.authorize` joins them.
  Handler tests replace it via `tests/helpers/authz.py`: `stub_authorize(monkeypatch)` (a spy) or
  `fake_uow(..., authorize=authorize_as(role))` (the real rule for a given role).
- **Workspaces** (the tenant wall; `workspaces` module, lowest layer, no RPC methods): every user
  and team has a `workspace_id`. `auth.register` (`registration`, top layer so it can call every
  module's local endpoints) opens one per sign-up: `workspaces`' `create_workspace` local
  endpoint (name compared by `workspace_slug`, i.e.
  spaces, case and accents ignored), the visitor's email made by `registration/domain/
  login_email.py` (`dbarre@blueharbor.test`), and the sample teams of `registration/domain/
  sample_workspace.py` (fictional colleagues sharing the visitor's password, one hash via
  `create_password_credentials`; tags via `tags`' `create_sample_tags`, some inactive, no audit;
  tasks via `tasks`' `create_sample_tasks`, which sets status, history and tags (a task gets each
  team tag with a keyword in its title) but writes no audit or webhook), all in the one request
  transaction. `teams.create` puts
  the team in the actor's workspace (slugs unique per workspace); `teams.addMember` finds only users
  of the team's workspace. `users.create` (`registration`'s `create_person`) adds a person to the
  actor's workspace: only someone who owns a team may (`teams`' `owns_a_team`); it locks the
  workspace (`lock_workspace`, first in the lock order), caps it at 50 people
  (`people_limit_reached`), numbers a taken address (`jsmith2@...`) and copies the creator's
  password hash (`auth`' `copy_password_credential`); the person starts in no team; not audited
  (the audit log is per team). The test helpers' users and teams are in a "Test" workspace
  (`TEST_WORKSPACE_ID`) that `migrated_db` inserts into the test database only, never a
  migration, so other databases start with no workspace. DB tests create accounts with
  `tests/helpers/http.py::create_account`, never `auth.register`, which would add sample teams.
- **Board positions** (`tasks.position`, per project and status column): `tasks.move` locks the
  project (via `projects`' `lock_project` local endpoint; a column's row locks can't hold back a
  task about to join it), then the task, then the two columns (`lock_columns`, `FOR UPDATE OF
  tasks`, rows in id order) and renumbers both 0..n-1. Only the moved task is saved through the
  ORM (version bump, audit, `task.updated`); neighbours shift via `set_positions`, a Core UPDATE
  that leaves their `version` alone. `tasks.create` and a status change in `tasks.update` append
  at the bottom of the column (`next_position`, under the project lock). Only the open columns
  are ordered by hand: done and cancelled tasks have a null `position` (a check constraint) and
  show latest `finished_at` first, so a move there renumbers only the source column, a move
  within one changes nothing, and done ↔ cancelled locks no column. A column is its open
  tasks plus those finished (`finished_at`, stamped on a status change) in the last 14 days
  (`tasks/domain/board.py`); older finished tasks are only in the list, so what `tasks.board`
  shows and what a move locks stay bounded. `tasks.board` sends each column's top
  `limit_<status>` cards (default 50, max 500) with per-column `total` and `older` counts.
- **WIP limits** (`memberships.wip_limit`, set by `teams.setMemberWipLimit`): a write that puts a
  task in progress for someone (`tasks.move`, or `tasks.update` changing status/assignee; the rule
  is `tasks/domain/wip.py`) locks their membership (`teams`' `lock_membership` local endpoint)
  after the project and before the task, then counts their in-progress tasks across the team's
  live projects (`projects`' `list_project_ids`, `tasks.count_in_progress`) and raises
  `WipLimitExceeded` (409 `wip_limit_exceeded`) at the limit. So a move's re-read of the task
  stays true, every status or assignee change takes the project lock, `tasks.update` included.
  `tasks.create` always starts a task in to-do, so it never checks.
- **Tags** (`tags` module; owners create, edit and delete them, `TAG_WRITE`): made inactive
  (`is_active`) to stop new use while staying on their tasks with their name taken, or deleted
  for good by `tags.delete`: the `task_tags.tag_id` cascade takes the tag off every task in one
  statement, and those tasks get no version bump, audit entry or `task.updated` (one
  `tag.deleted` audit entry and webhook instead). A team has at most 10 (`MAX_TAGS_PER_TEAM`),
  inactive ones included: `tags.create` locks the team (`teams`' `lock_team` local endpoint) and
  counts before inserting, past it `tag_limit_reached`. A task's tags are `task_tags` rows owned
  by `tasks`; `tasks.setTags` replaces the whole set under the task's lock, checks the ids
  through `tags`' `find_tags` local endpoint, which share-locks them (`FOR SHARE`) so a
  concurrent delete can't leave a dangling link (other team's, unknown or just-deleted ids are
  `unknown_tag`; adding an inactive tag is `tag_inactive`, keeping one is fine), and bumps the
  task's version via `Task.touch`. `tags.list` gives each tag's `task_count` (live tasks in
  live projects).
- **Leaving a team** (`teams.removeMember`, and `teams.changeMemberRole` to viewer): the member's
  open (to-do, in-progress) tasks in the team's live projects become unassigned, each audited and
  sent as `task.updated`; done and cancelled tasks keep their assignee. Both RPC slices live in
  `tasks` (the layer that may touch tasks); the membership rules (only owner, audit) stay in
  `teams` as `remove_member` and `change_member_role` local endpoints, which lock the membership
  before `tasks` locks the member's tasks (`lock_open_assigned_to`). `tasks.create` and
  `tasks.update` check a new assignee under that same membership lock (`lock_membership`, after
  the project), so an assignment can't slip past a removal. `teams.listMembers` gives each
  member's `open_tasks`, which the Members page states before removing or demoting them.
- **Comments** (`comments` module, above `tasks`): every member may comment, viewers included
  (`COMMENT_WRITE` is in every role). `comments.add` finds the task through `tasks`' `find_task`
  local endpoint and its team through `projects`' `find_project`, so a missing or deleted task, one
  in a deleted project and one in another team are the same `NotFound`; it audits
  `comment.created` and sends the `comment.created` webhook. `comments.list` (read side) sends a
  task's latest `limit` comments (default 20, max 500) oldest first, with `has_more`.
  `comments.delete` hides a comment (`deleted_at`): anyone may delete their own (`COMMENT_WRITE`),
  only owners someone else's (`COMMENT_DELETE_ANY`, `action_to_delete`); audited, no webhook.
- **Webhooks** (`webhooks` module; owners register, list and delete them, `TEAM_MANAGE`): a
  writing slice queues a `webhook_deliveries` row per active webhook in its own transaction (the
  outbox), and the `worker` service (`python -m app.modules.webhooks.features.deliver_webhooks`,
  `worker.py`) sends them. The worker is **the one exception to "never commit"**: it has no
  request, so it opens its own sessions and commits each step: `claim` locks due rows
  (`FOR UPDATE OF webhook_deliveries SKIP LOCKED`, so workers never share one), marks them
  `in_flight` with a 2-minute lease in `next_attempt_at` and commits before any HTTP; the sends
  run with no transaction open; `record` saves each result in its own transaction and drops one
  whose lease another worker has since taken over. A worker that dies mid-send leaves its rows to
  be reclaimed when the lease runs out, so delivery is at-least-once (receivers dedupe on
  `X-Delivery-Id`). Retries wait `WEBHOOK_RETRY_DELAYS` (default `30,120` s: 3 attempts); a
  delivery that fails them all counts toward the webhook's `consecutive_failures`, and the 3rd in
  a row disables it (`disabled_reason`) and cancels its pending rows; a success resets the count;
  only an owner re-enables it (`webhooks.enable`, audited). `webhooks.deliveries` (read side)
  pages a webhook's log newest first, a deleted webhook's included.
  SSRF: `domain/url_policy.py::check_url` (https on 443, no
  userinfo, no localhost or private/reserved IP literal) runs at registration and again before
  each send, where the host is also resolved, every address must be public, and the request is
  pinned to the checked IP (`Host` header plus `sni_hostname`); redirects are never followed.
  `WEBHOOK_ALLOWED_HOSTS` (exact `host:port`, demo only) skips the address rules for a host.
- Writing slices record their own audit entry and enqueue their own webhook events through the UoW (committed by `get_session`; do not call `commit()`). Lock order everywhere: workspace → team → project → membership → tasks. Optimistic locking via `version_id_col`; pessimistic via `with_for_update` inside repository methods only.

**Read side: `app/queries/<area>/<slice>/`.** Reads that need joins across modules live here, one
folder per RPC read (`rpc_endpoint.py`, `schemas.py`, `handler.py`, `query.py`, `model.py`,
`unit_of_work.py`, `tests/`), listed in `app/queries/routers.py`. Today: `tasks.list`, `tasks.get`,
`tasks.getByKey`, `tasks.board`, `teams.listMembers`, `teams.listCandidates` (the workspace's
people not in the team, for the Add member picker), `teams.list`, `teams.info`, `projects.list`,
`projects.get`, `tags.list`, `comments.list`, `users.list` (the people of the caller's
workspace, each with their teams and roles; anyone signed in), `webhooks.list`, `webhooks.deliveries` and
`audit.list` (owners only; `entity_type` and `actor_id` filters, newest first, each entry joined
to its actor's name), and `dashboard.get` (the caller's open tasks across the teams they are in, in
lists that don't overlap except In progress, which has every one of them in progress; their WIP
per team and a 14-day due count; plus, for the teams they own (`TEAM_MANAGE`), everyone's
overdue and urgent/high tasks, each member's load (inactive
members only while they hold open tasks) and each team's unassigned open tasks; `today` is the
browser's date, so "overdue" follows the user's calendar; `team_id` narrows to one team).
The handler authorizes first when the read is scoped to a team (as in the modules) and calls the
query through a protocol, so it is tested with fakes; `query.py` holds the SQL and is tested against
Postgres. `app/queries` may import every module's `persistence/tables.py`, its `domain` value types
and the `local_endpoint.py` of its features, but never repositories, mappers or other features. It
only reads, and nothing in `app/modules`, `app/shared` or `app/persistence` imports it
(`.importlinter`, `tests/architecture/test_queries_architecture.py`). A Core select on a `Table`
skips the ORM soft-delete listener, so a query must filter `<table>.c.deleted_at.is_(None)` itself
(`tests/architecture/test_read_side.py` fails if it doesn't). A query slice imports no other slice
and there is no shared code between them: each defines its own model, schemas and SQL, so changing
one read can never affect another.

No SQLite anywhere (`with_for_update` is ignored by it). SQLAlchemy 2.0 `select()` style only.

## Testing notes

- `tests/conftest.py` points `DATABASE_URL` at `TEST_DATABASE_URL` before the app is imported, and `migrated_db` runs `alembic upgrade head` once per session (migrations are tested). `alembic/env.py` honors `ALEMBIC_DATABASE_URL`.
- Use the `client` fixture (no DB) or `db_client` (`@pytest.mark.db`). Handler tests use tiny in-memory fakes of the repositories behind the real feature unit of work: `tests/helpers/uow.py::fake_uow(LoginUnitOfWork, credentials=FakeCredentials())` overrides the named properties; DB tests that need rows from another module use `tests/helpers/db.py` helpers, which may reach into any module. pytest runs with `--import-mode=importlib`, so test file names may repeat across slices.
- Frontend tests use Vitest + RTL + MSW 3 (`onUnhandledFrame`, not `onUnhandledRequest`); `baseApi` uses an absolute `window.location.origin` base URL so `fetch` works under jsdom.

## Frontend notes

- Layout: `src/features/<name>` is one screen or capability (`home`: `/`, the `dashboard` once
  the user is in a team, else a welcome; `dashboard`: due-date strip, the user's lists and the
  owner sections, team filter in the address; a task opens as the `TaskSheet` over it at
  `/tasks/:taskTeamSlug/:taskKey`; a team has no page of its own, `/teams/:slug`
  redirects to its projects; `login`, `register` (a line under the button: creating a
  workspace means agreeing to the Terms), `teams`,
  `members` (with each member's WIP-limit field; Add member picks from `teams.listCandidates`),
  `people`: the workspace's People page at `/people` (linked above the team switcher; search in the
  address; team owners get Create person; "N of 50 people" from `users.list`'s `people_count` and
  `people_limit`), `projects`: the project list with search, sort, create, rename and delete (a
  project's own address redirects to its tasks); `tasks`: a project's task list with create and delete, and the detail sheet with its edit form
  and version-conflict dialog, and its tag picker (`TaskTags`: ticks are kept until Save sends
  them in one `tasks.setTags`, so an inactive tag unticked by mistake can be ticked again; Edit
  waits for the task to reload with its new version); `board`: the kanban board, dnd-kit (`@dnd-kit/react`) cards dragged
  by a grip handle, `tasksMove` patched optimistically in `enhanced.ts`; a project's address opens
  the list or board last used, remembered in the `ui` slice); `tags`: the team's Tags page (search,
  All/Active/Inactive switch, sortable Name and Active columns, a Tasks count), its create, edit
  and delete dialogs (owners only; delete says how many tasks lose the tag; palette swatches in
  `ColorPicker`; chip colors are `--tag-<color>` tokens, `TagChip`); `comments`: the thread
  and composer at the foot of the task sheet (every role may comment; "Show earlier" asks for 20
  more; a trash icon on your own comments, on all of them for owners, opens a confirmation);
  `webhooks`: the owners-only Webhooks page (list with Active/Disabled, register dialog with
  event checkboxes, the signing secret shown once in `SecretDialog` with a copy button, delete);
  `audit`: the owners-only Audit log page (kind and person filters in the address, "Load more"
  pages merged into one RTK Query cache entry in `enhanced.ts`, a row expands to its
  before/after table; `entries.ts` turns entries into words);
  `help`: the Help page at `/help` (user menu), one anchored section per topic
  (`sections.ts`); refusals link to theirs (`WipLimitHelpLink`); its limits restate the server's;
  cross-cutting session code (slice, bootstrap, `RequireAuth`, `useLogout`) lives in
  `src/auth`; shell widgets (`AppShell` with the `Sidebar` rail and `Breadcrumbs`, both driven by
  `useCurrentPlace` and headed by the workspace's name, `useWorkspace` reading `users.me`, plus `PageHeader`, `AuthLayout`, `UserMenu`) in `src/components/layout`;
  shared pieces (`TagChip`, `TagChips`, `RowActionButton`, `DataTable`, `SortHeader`,
  `SearchBox`, `KeyStamp`, `TermsLink`: the terms of use in a dialog, opened from every
  footer's `Copyright` and the Register page, with no address of their own) in
  `src/components`. Errors stay until dismissed:
  `errorToast(title, why)` for a toast (never a bare `toast.error`), `ErrorNote` inline where it
  happened; both carry the one
  error mark (destructive left rule on a faint tint, styled in `src/index.css`).
- Theme tokens are in `src/index.css`: paper/ink, a slate `sidebar` rail and one marigold `signal`
  used only for "you are here" and focus. Headings use `font-heading` (Bricolage Grotesque).
  The rail renders once (aside on `lg`+, drawer below), so tests never see duplicate nav links.
- Server state lives in RTK Query (generated hooks injected into `baseApi`, enhanced in `src/api/enhanced.ts`); Redux slices hold client state only. Read methods are `GET` and so are queries by verb; the operation-id regex in `openapi-config.ts` that forces POST reads to queries should go away once all reads are `GET` (until then, extend it for any remaining POST read).
- A `GET` list argument goes out as a repeated key (`tags=a&tags=b`, what FastAPI reads as a list):
  `fetchBaseQuery` uses `toQueryString` (`src/api/queryString.ts`) as its `paramsSerializer`,
  since plain `URLSearchParams` would send `tags=a,b`.
- **Sheet or dialog.** Something you open to read and stay in gets a side `Sheet` with its own
  address, keeping the list or board beside it (the task: `TaskSheet` at
  `/projects/:projectKey/tasks/:taskKey`, or `/tasks/:taskTeamSlug/:taskKey` over the dashboard). A quick edit of a few fields, a create form, or a
  confirmation gets a `Dialog` with no address (tags, projects, teams, members, deletes, and
  creating a task, which has nothing to read until it exists).
- Every dialog has a visible **Cancel** button (`<Button type="button" variant="outline">`, first in the `DialogFooter`) that closes it without calling the API, in addition to the corner close icon and Escape. Confirmation dialogs (e.g. `RemoveMemberDialog`) follow the same rule.
- shadcn style is `base-nova` (Base UI, not Radix): triggers use the `render` prop (e.g. `<Button render={<Link … />}>`), not `asChild`. Add components with `pnpm dlx shadcn@latest add <name>`.
- Vite proxies `/api`, `/healthz`, `/readyz` to `API_PROXY_TARGET` (default `http://localhost:8000`).
- pnpm 12 blocks dependency build scripts; approvals live in `frontend/pnpm-workspace.yaml` (`allowBuilds`). TypeScript is pinned to 6.0 because typescript-eslint doesn't support 7.
