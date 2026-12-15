# Team Task Tracker

A team task tracker with projects, a kanban board, WIP limits, tags, comments, webhooks and an
audit log. FastAPI + SQLAlchemy 2.0 backend (Slack-style RPC API, vertical slices, hexagonal
database access, DDD aggregates) and a React + TypeScript frontend (Vite, shadcn/ui, Redux
Toolkit / RTK Query generated from the backend's OpenAPI schema).

|                                                                                                      |                                                                                                    |
| ---------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| ![Dashboard: what is due, in progress and up next across your teams](docs/screenshots/dashboard.png) | ![Kanban board with To do, In progress, Done and Cancelled columns](docs/screenshots/board.png)    |
| **Dashboard**: your due dates, in-progress work against your WIP limits, and what's next.            | **Board**: drag cards between columns; positions and WIP limits hold under concurrent moves.       |
| ![Task list with search, filters and sortable columns](docs/screenshots/task-list.png)               | ![Task sheet open over the board, with fields, tags and comments](docs/screenshots/task-sheet.png) |
| **Task list**: search, filter by status, priority, assignee and tags, sort any column.               | **Task sheet**: opens beside the list or board with its own address; edit, tag, comment.           |

## Quick start

Requires Docker, [uv](https://docs.astral.sh/uv/) and pnpm.

```sh
make up                      # db, api, worker, frontend -> http://localhost:5173
```

Sign up with a name, a workspace name and a password: you get a sample coffee-roaster company
with two teams, three projects and 75 tasks to explore (see [Workspaces](#workspaces)).

Without Docker for the apps (Postgres still in Docker):

```sh
docker compose up -d db
cd backend && cp .env.example .env && uv sync && uv run alembic upgrade head
uv run uvicorn app.main:app --reload      # http://localhost:8000/docs
cd frontend && pnpm install && pnpm dev   # http://localhost:5173
```

## Make targets

`up`, `down`, `backend-test`, `frontend-test`, `lint`, `migrate`, `api-types`; `dev-up`,
`dev-migrate`, `db-reset` and `dev-db-reset` for the local databases.

## Architecture

The details, diagrams and checklists are in [backend/README.md](backend/README.md) and
[frontend/README.md](frontend/README.md). In short:

- **Modular monolith.** The backend is split into modules (`workspaces`, `users`, `auth`,
  `audit`, `webhooks`, `teams`, `projects`, `tags`, `tasks`, `comments`, `registration`), layered
  so a module only calls the ones below it, and only through a feature's `local_endpoint.py`.
  `import-linter` and architecture tests enforce it.
- **Vertical slices.** One RPC method is one folder: endpoint, schemas, handler, unit of work,
  events, tests. Slices never import each other.
- **Hexagonal database access.** Handlers are plain async functions with no FastAPI or
  SQLAlchemy. They see repositories only through protocols on the slice's unit of work, which
  plugs in SQL repositories in the app and in-memory fakes in tests. One request is one
  transaction, committed by the session dependency.
- **DDD aggregates.** Every entity is an aggregate root, and roots refer to other roots **by id
  only**: `Task.project_id`, never `Task.project`. There is no ORM `relationship()` between
  entities (a test enforces it); a handler loads a related aggregate through its repository or
  another module's local endpoint. See
  [Domain-Driven Design](backend/README.md#domain-driven-design-aggregates-reference-each-other-by-id).
- **Read side.** Reads that join modules (task list, board, dashboard, audit log) are separate
  query slices in `app/queries/`, so they can't affect the write model.
- **Slack-style RPC API.** `/api/<family>.<method>`, `GET` for reads (query string) and `POST`
  for writes (JSON), always answering `{"ok": true, ...}` or
  `{"ok": false, "error", "message", "details"}` with real HTTP statuses. See
  [RPC conventions](backend/README.md#rpc-conventions).
- **Generated client.** The frontend's RTK Query hooks are generated from the OpenAPI schema
  (`make api-types`); CI fails if they drift.

## Concurrency control

Each kind of conflict gets the cheapest correct tool; the full table is in
[backend/README.md](backend/README.md#concurrency-control).

- **Optimistic locking** for task edits: every task has a `version`, and an edit based on an older
  one is refused with 409 `task_version_conflict`. The task sheet then shows what changed and lets
  you keep their version or save over it.
- **Pessimistic row locks** (`SELECT ... FOR UPDATE`) where a check must not race: the project row
  while a task number is allocated (keys are gap-free), the columns while a card is moved
  (positions stay 0..n-1), the assignee's membership while a WIP limit is checked, the team's
  owners before a demotion (a team never loses its last owner), the team or workspace before a
  capped insert (10 tags, 50 people).
- **`SKIP LOCKED`** for the webhook outbox, so several workers share the queue without waiting on
  each other.
- **One lock order everywhere**: workspace -> team -> project -> membership -> tasks, so
  concurrent requests can't deadlock. Tests fire real concurrent requests at Postgres to prove each
  of these (twenty creates get keys 1 to 20, five moves past a WIP limit let exactly one through).

## Workspaces

This is a demo that strangers sign up to, so each sign-up gets a **workspace** of its own and
nobody sees anyone else's. `auth.register` takes a full name, a workspace name (spaces allowed)
and a password:

- **Sign-in email.** The visitor's address is made from their name and the workspace: first
  initial and last name at `<workspace>.test` ("Dana Barre" in "Blue Harbor" signs in as
  `dbarre@blueharbor.test`). `.test` is reserved, so no address can be a real company's.
- **Unique names.** Workspace names are compared with spaces, case and accents ignored, so
  "Blue Harbor" and "blueharbor" clash (`workspace_taken`); at least three letters or digits.
- **Sample company.** The workspace starts as a coffee roaster with two teams owned by the
  visitor: Digital (the online shop and the mobile ordering app) and Roastery (roastery
  operations), each with three contributors and a viewer, and 25 tasks per project. Each team
  has a few tags (Digital: bug, accessibility, customer request, quick win and an inactive
  holiday launch; Roastery: food safety, maintenance, training, needs budget) on about a third
  of its tasks.
  The colleagues are fictional, sign in with the visitor's password (so the visitor can try the
  contributor and viewer views) and have the same kind of address; one whose address would be the
  visitor's own is swapped for a spare.
- **The wall.** Every user and team belongs to one workspace. Team slugs are unique per workspace,
  and `teams.addMember` only finds people of the team's workspace (anyone else is the same
  `user_not_found` as an unknown user id).
- **People.** The People page (`users.list`) shows everyone in the workspace with the teams they
  are in. Anyone who owns a team can create a person by name (`users.create`): their address is
  made the same way (numbered when taken, `jsmith2@...`), they sign in with the creator's
  password, and they start in no team until an owner adds them. A workspace holds at most 50
  people (`people_limit_reached`).

## Auth

Email + password accounts (`auth.register`, `auth.login`, `auth.refresh`, `auth.logout`) and `users.me`.

- **Tokens.** Login returns a short-lived JWT access token (`JWT_ACCESS_TTL_MINUTES`, default 15),
  which the frontend keeps in memory only. A random refresh token is set as an HttpOnly cookie; only
  its hash is stored in the `refresh_tokens` table. On page load the client silently calls
  `auth.refresh`, and it does the same transparently when an access token expires.
- **Rotation.** Each refresh marks the presented token as used and issues a new one in the same family.
- **Session lifetime.** Absolute, `JWT_REFRESH_TTL_DAYS` (default 7) from login; rotation does not
  extend it.
- **Logout** revokes the whole token family and clears the cookie.
- **No reuse detection (by decision).** Replaying an already-used refresh token is simply rejected;
  it does not revoke the family.
- **Login rate limit** (5 login requests per minute per client IP; sign-ups 10) is in-memory and per process, so it is not
  shared across workers or restarts. Use a shared store if you scale out.
- **Settings.** `TRUST_FORWARDED_FOR=true` makes the limiter use `X-Forwarded-For` for the client IP
  (only behind a trusted proxy; otherwise clients can spoof it). The dev (Vite) and prod (nginx)
  proxies overwrite `X-Forwarded-For` with the connecting address (nginx: its `CLIENT_IP`, the
  edge's `X-Real-IP` on Railway), and `make up` / docker compose
  enables `TRUST_FORWARDED_FOR` for the `api` service; running uvicorn directly keeps it off.
  `COOKIE_SECURE=true` adds the
  `Secure` flag to the refresh cookie; set it in production (HTTPS). Also set a real `JWT_SECRET`.

## Teams and members

Users belong to teams (`teams.create`, `teams.list`, `teams.info`) with one role per
membership: `owner`, `contributor` or `viewer`. Owners manage the team:

- **Methods.** `teams.listMembers` and `teams.listCandidates` (`GET`s; the second lists the
  workspace's people not in the team yet, searchable by name or email, for the Add member picker),
  `teams.addMember` (by `user_id`, for someone of the workspace, with the role to give),
  `teams.changeMemberRole`, `teams.setMemberWipLimit` and `teams.removeMember`.
- **Owners only.** Contributors and viewers get `permission_denied` from all six.
- **Clear errors.** Adding an unknown user fails with `user_not_found`, and adding someone who is
  already a member with `already_member`. Demoting or removing the only owner fails with
  `last_owner`, so a team always keeps at least one owner.
- **Audit trail.** Each change records who did what to whom (`team.member_added`,
  `team.member_role_changed`, `team.member_wip_limit_changed`, `team.member_removed`), including the
  role or limit before and after for a change.
- **WIP limits.** Each member has a work-in-progress limit in the team (3 by default, 1 to
  99, or `null` for none): the most tasks assigned to them that may be in progress at once,
  across all of the team's live projects. Putting a task in progress for someone at their
  limit (moving it on the board, or editing its status or assignee) fails with 409
  `wip_limit_exceeded`, with `wip_limit` and `in_progress` in `details`. Lowering a limit leaves
  tasks already in progress alone. Concurrent requests can't slip past the limit: each locks the
  assignee's membership row before counting (lock order project → membership → tasks), so a
  test of five simultaneous moves for someone with limit 3 and 2 in progress lets exactly one
  through.
- **Members page.** Owners get Members in the sidebar, which opens
  `/teams/<slug>/members`: a table of name, email, role and WIP limit, an Add member picker of the
  workspace's people not in the team yet, a role dropdown and a WIP-limit field (saved on Enter or leaving the field, empty for no limit)
  on each row, and a Remove button that asks for confirmation. Controls for the only owner
  are disabled with an explanation. Contributors and viewers see no button, and visiting the URL shows
  them that the page is not available.

## Projects

Each team has projects, identified within it by a short key such as `API`.

- **Methods.** `projects.create`, `projects.rename` and `projects.delete` (all `POST`), and
  `projects.list` and `projects.get` (both `GET`; `get` looks a project up by its key).
- **Who can do what.** Every member can list and view projects. Contributors and owners can create
  and rename them. Only owners can delete them. Anyone else gets `permission_denied`.
- **Keys.** A key is two to six capital letters, is unique within a team (the same key may
  exist in another one) and never changes when the project is renamed. A badly formed key is
  rejected with a message saying what a valid key looks like, and a key already in use fails with
  `key_taken` and changes nothing.
- **Listing.** Projects come back ordered by key (or by name), searchable, a page at a time (`limit`, default 25, at most
  100). The response carries `response_metadata.next_cursor` while there are more, which is passed
  back as `cursor` to get the next page.
- **Deleting hides.** A deleted project is soft-deleted: it disappears from the list and `get`
  reports it as `not_found` (as it does for a project in another team), but the row is kept
  so it can be recovered.
- **Audit trail.** Each change records who did what to which project (`project.created`,
  `project.renamed`, `project.deleted`). A rename records the name before and after, and is skipped
  when the name does not actually change.
- **Projects page.** Projects in the sidebar opens `/teams/<slug>/projects`: a searchable,
  sortable table of key and name. Contributors and owners get a Create project dialog (the key is capitalised as it is typed
  and checked before sending, and a taken key is reported next to the key field) and a pencil icon
  on each row to rename. Owners also get a trash icon that asks for confirmation before deleting.
  Viewers see the list without any of those controls. Each key links to
  `/teams/<slug>/projects/<KEY>`, which opens the project's task list or board (whichever was used
  last), or a "not found" page for a deleted or unknown one.

## Tasks

Each project holds tasks, each with a sequential key built from the project's key, such as `API-7`.

- **Methods.** `tasks.create`, `tasks.update`, `tasks.move`, `tasks.setTags` and `tasks.delete`
  (all `POST`), and `tasks.get` (by id), `tasks.getByKey` (by key within a team), `tasks.list` (a
  project's tasks) and `tasks.board` (its kanban columns), all `GET`.
- **Who can do what.** Every member can list and open tasks. Contributors and owners can create
  and delete them. Viewers get `permission_denied`. A project that is missing, deleted or in
  another team is reported as `not_found`.
- **Creating.** A task needs a title (not empty, at most 200 characters). It may also have a
  description (empty by default), a priority of `low`, `medium` (default), `high` or `urgent`, an
  assignee and a due date. The assignee must be a contributor or owner of the team,
  otherwise the request fails with `invalid_assignee` and nothing is created. New tasks start as
  to do. Choosing another starting status is not supported yet.
- **Keys.** Numbers run 1, 2, 3, ... per project, so two projects can both have a task 1. The
  project row is locked while a number is taken, so tasks created at the same moment never share
  a number and none is skipped (a test creates twenty at once and checks for exactly 1 to 20).
- **Listing.** Tasks come back newest first by default, a page at a time (`limit`, default 25,
  at most 100), with `response_metadata.next_cursor` while there are more. They can be filtered by
  status, priority, assignee (or unassigned), tags and a search of the key or title, sorted by any
  column, and deleted tasks listed on their own.
- **Editing.** `tasks.update` changes any field and carries the `version` it was based on; an
  older version is refused with 409 `task_version_conflict` (see
  [Concurrency control](#concurrency-control)). Real changes are audited field by field and sent
  as a `task.updated` event.
- **Board.** `tasks.board` returns the four columns (to do, in progress, done, cancelled). To do and
  in progress keep the order cards were dragged to (`tasks.move`); done and cancelled show the
  latest finished first, and only the last 14 days of them (older ones stay in the list).
- **Deleting hides.** A deleted task is soft-deleted: it leaves the list, and `get` and `getByKey`
  report it as `not_found`, but the row is kept so it can be recovered.
- **Events and audit trail.** Creating and deleting a task each queue a `task.created` or
  `task.deleted` event for the team's webhooks, and record who did what to which task.
- **Tasks page.** `/teams/<slug>/projects/<KEY>/tasks` is a table of ID, title, assignee,
  priority, status and due date with search, filters and sortable columns; a List / Board switch
  goes to `/teams/<slug>/projects/<KEY>/board`, where cards are dragged by their grip.
  Contributors and owners get a Create task dialog (title, description, priority, assignee and due
  date, with problems shown next to the field) and a trash icon on each row that asks for
  confirmation. Viewers see the list without those controls. Each ID opens
  `.../tasks/<KEY>-<n>` (or `.../board/<KEY>-<n>`): a sheet over the list or board with the task's
  fields, an Edit form, its tags and its comments, or "Task not found" for a deleted or unknown
  task.

## Tags, comments, dashboard and audit log

- **Tags.** Owners create, edit, deactivate and delete up to 10 tags per team on the Tags page;
  anyone who can edit tasks ticks them on a task (`tasks.setTags`). An inactive tag stays on its
  tasks but can't be added again; deleting one takes it off every task.
- **Comments.** Every member, viewers included, can comment on a task (`comments.add`); the sheet
  shows the latest 20 with "Show earlier". Anyone can delete their own comment, owners anyone's.
- **Dashboard.** `/` shows your overdue, due-this-week, in-progress and up-next tasks across your
  teams, a 14-day due-date strip and your WIP per team; owners also see each member's load and the
  team's overdue and urgent work (`dashboard.get`).
- **Audit log.** Owners see who changed what and when (`audit.list`), filtered by kind of entity
  and by person, newest first with "Load more"; a row expands to its before and after values.
- **Help.** `/help`, from the user menu, explains roles, the board, WIP limits and the rest.

## Webhooks

Team owners register HTTPS endpoints on the team's **Webhooks** page and pick the events
they want (task created, updated or deleted, tag deleted, comment added). The signing secret is
shown once, at registration.

- **Delivery.** A change queues one delivery per matching webhook in the same transaction as the
  change itself, and the `worker` service sends it: a JSON `POST` with `X-Event`,
  `X-Delivery-Id` and `X-Signature: sha256=<hex HMAC-SHA256 of the raw body with the secret>`,
  10 second timeout, redirects not followed. Delivery is at least once: dedupe on
  `X-Delivery-Id`.
- **Retries and auto-disable.** A failed attempt (non-2xx, timeout, connection error) is retried
  after 30 s and then 2 min (`WEBHOOK_RETRY_DELAYS`). When 3 deliveries in a row fail every
  attempt, the webhook is disabled and its waiting deliveries cancelled; an owner turns it back
  on with **Enable**. Each webhook's **Deliveries** log shows every attempt's outcome, refreshed
  live.
- **No internal targets.** A webhook URL must be `https` on port 443, with no username or
  password, and must not be localhost or a private, loopback, link-local (cloud metadata) or
  reserved address. The host is resolved again before every send, every address must be public,
  and the request goes to the address that was checked.

### Webhook demo

`tools/webhook-receiver` is a tiny receiver that logs each delivery and checks its signature.

```sh
cp .env.example .env                       # allows the receiver's address, retries every 5 s
docker compose --profile demo up -d --build
```

1. Open `http://localhost:5173`, go to a team's Webhooks page and register
   `http://webhook-receiver:8080/hook` for "Task created". Paste the secret it shows into `.env`
   as `WEBHOOK_RECEIVER_SECRET`, then `docker compose --profile demo up -d webhook-receiver`.
2. Create a task. `docker compose logs -f webhook-receiver` shows
   `task.created delivery … signature OK`, and the webhook's Deliveries log shows Delivered.
3. Set `WEBHOOK_RECEIVER_STATUS=500` in `.env`, run the `up` command from step 1 again, and
   create three tasks. Each delivery is tried 3 times (`HTTP 500`) and fails; after the third
   the webhook shows Disabled. **Enable** turns it back on.

`WEBHOOK_ALLOWED_HOSTS` lets an exact `host:port` through the address rules (and allows plain
`http` for it). It is for the demo only: leave it unset in real use.

## Deploying to Railway

One Railway project, four services. Only `web` has a public domain, so the browser sees one
origin (first-party refresh cookie, no CORS) and the api is reachable only over the private
network. Railway has no access to GitHub: the services have no source, and code reaches them
only through `railway up`.

**Deploy:** Actions tab → **deploy** → **Run workflow** (on `main`; pick `all`, `backend` or
`frontend`). `.github/workflows/deploy.yml` runs the backend and frontend CI first, then uploads
the commit with the Railway CLI: api, then worker, then web. It needs the repository secret
`RAILWAY_TOKEN`, a Railway project token for `production` (Railway project → Settings → Tokens),
which can deploy to this project and nothing else. From a laptop: `railway up --service api --ci`.

The service settings live in Railway, not in the repo (Railway's `railway.toml` is deprecated, and
its replacement, `.railway/railway.ts`, assumes a GitHub source):

| Service | Root directory | Settings | Variables |
|---|---|---|---|
| `Postgres` | Railway's Postgres | | |
| `api` | `/backend` | pre-deploy `alembic upgrade head`, health check `/readyz` | `DATABASE_URL=${{Postgres.DATABASE_URL}}`, `PORT=8000`, `JWT_SECRET`, `COOKIE_SECURE=true`, `TRUST_FORWARDED_FOR=true` |
| `worker` | `/backend` | start `python -m app.modules.webhooks.features.deliver_webhooks`, restart always | `DATABASE_URL=${{Postgres.DATABASE_URL}}` |
| `web` | `/frontend` | health check `/`, domain on port 8080 | `API_UPSTREAM=api.railway.internal:8000`, `CLIENT_IP=$http_x_real_ip`, `PORT=8080` |

- **Database URL.** Railway's `postgresql://` URL is used as is: the settings switch it to the
  asyncpg driver (`app/config.py`).
- **Migrations** run as the api's pre-deploy command; a failing one stops the deploy and the old
  version keeps serving. The worker deploys after the api, so it sees the new schema.
- **`PORT`** is what Railway's health check dials. The api listens on 8000 over IPv4 and IPv6
  (Railway checks it over IPv6); nginx listens on the web service's `PORT`.
- **`CLIENT_IP`** is the nginx expression for the client's address, passed to the api as
  `X-Forwarded-For` for the login rate limit. Railway's edge replaces any client-sent `X-Real-IP`
  with the real address (checked: forged values are still limited); the default, `$remote_addr`,
  would be the edge itself.
- **`JWT_SECRET`**: a random value
  (`python -c "import secrets; print(secrets.token_urlsafe(64))"`), sealed in Railway. Changing it
  signs everyone out.
- Leave `WEBHOOK_ALLOWED_HOSTS` unset.

## Layout

- `backend/` — uv-managed Python project ([README](backend/README.md)). Modules under
  `app/modules/` (`workspaces`, `users`, `auth`, `audit`, `webhooks`, `teams`, `projects`, `tags`,
  `tasks`, `comments`, `registration`, `health`), each with `domain/`, `features/` (one folder per
  use case) and `persistence/`; cross-module reads in `app/queries/`; shared persistence plumbing
  in `app/persistence/`.
- `frontend/` — Vite app ([README](frontend/README.md)); API client generated from the backend
  OpenAPI schema (`make api-types`).
- `docs/screenshots/` — the screenshots above.
- `tools/webhook-receiver/` — the demo webhook receiver (standard library only).
