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

`up`, `down`, `backend-test`, `frontend-test`, `lint`, `migrate`, `api-types`.

## Workspaces

This is a demo that strangers sign up to, so each sign-up gets a **workspace** of its own and
nobody sees anyone else's. `auth.register` takes a full name, a workspace name (spaces allowed)
and a password:

- **Sign-in email.** The visitor's address is made from their name and the workspace: first
  initial and last name at `<workspace>.test` ("Dana Barre" in "Blue Harbor" signs in as
  `dbarre@blueharbor.test`). `.test` is reserved, so no address can be a real company's.
- **Unique names.** Workspace names are compared with spaces, case and accents ignored, so
  "Blue Harbor" and "blueharbor" clash (`workspace_taken`); at least three letters or digits.
- **Sample orgs.** The workspace starts with its own Aurora Orbital and Fernwood Coffee Roasters,
  owned by the visitor, each with three contributors and a viewer and three projects of 25 tasks.
  The colleagues are fictional, sign in with the visitor's password (so the visitor can try the
  contributor and viewer views) and have the same kind of address; one whose address would be the
  visitor's own is swapped for a spare.
- **The wall.** Every user and org belongs to one workspace. Org slugs are unique per workspace,
  and `orgs.addMember` only finds people of the org's workspace (anyone else is the same
  `user_not_found` as an unknown user id).
- **People.** The People page (`users.list`) shows everyone in the workspace with the orgs they
  are in. Anyone who owns an org can create a person by name (`users.create`): their address is
  made the same way (numbered when taken, `jsmith2@...`), they sign in with the creator's
  password, and they start in no org until an owner adds them. A workspace holds at most 50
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
  proxies overwrite `X-Forwarded-For` with the connecting address, and `make up` / docker compose
  enables `TRUST_FORWARDED_FOR` for the `api` service; running uvicorn directly keeps it off.
  `COOKIE_SECURE=true` adds the
  `Secure` flag to the refresh cookie; set it in production (HTTPS). Also set a real `JWT_SECRET`.

## Organizations and members

Users belong to organizations (`orgs.create`, `orgs.list`, `orgs.info`) with one role per
membership: `owner`, `contributor` or `viewer`. Owners manage the team:

- **Methods.** `orgs.listMembers` and `orgs.listCandidates` (`GET`s; the second lists the
  workspace's people not in the org yet, searchable by name or email, for the Add member picker),
  `orgs.addMember` (by `user_id`, for someone of the workspace, with the role to give),
  `orgs.changeMemberRole`, `orgs.setMemberWipLimit` and `orgs.removeMember`.
- **Owners only.** Contributors and viewers get `permission_denied` from all six.
- **Clear errors.** Adding an unknown user fails with `user_not_found`, and adding someone who is
  already a member with `already_member`. Demoting or removing the only owner fails with
  `last_owner`, so an organization always keeps at least one owner.
- **Audit trail.** Each change records who did what to whom (`org.member_added`,
  `org.member_role_changed`, `org.member_wip_limit_changed`, `org.member_removed`), including the
  role or limit before and after for a change.
- **WIP limits.** Each member has a work-in-progress limit in the organization (3 by default, 1 to
  99, or `null` for none): the most tasks assigned to them that may be in progress at once,
  across all of the organization's live projects. Putting a task in progress for someone at their
  limit (moving it on the board, or editing its status or assignee) fails with 409
  `wip_limit_exceeded`, with `wip_limit` and `in_progress` in `details`. Lowering a limit leaves
  tasks already in progress alone. Concurrent requests can't slip past the limit: each locks the
  assignee's membership row before counting (lock order project → membership → tasks), so a
  test of five simultaneous moves for someone with limit 3 and 2 in progress lets exactly one
  through.
- **Members page.** Owners get a Members button on the organization page, which opens
  `/orgs/<slug>/members`: a table of name, email, role and WIP limit, with a form to add a person,
  a role dropdown and a WIP-limit field (saved on Enter or leaving the field, empty for no limit)
  on each row, and a Remove button that asks for confirmation. Controls for the only owner
  are disabled with an explanation. Contributors and viewers see no button, and visiting the URL shows
  them that the page is not available.

## Projects

Each organization has projects, identified within it by a short key such as `API`.

- **Methods.** `projects.create`, `projects.rename` and `projects.delete` (all `POST`), and
  `projects.list` and `projects.get` (both `GET`; `get` looks a project up by its key).
- **Who can do what.** Every member can list and view projects. Contributors and owners can create
  and rename them. Only owners can delete them. Anyone else gets `permission_denied`.
- **Keys.** A key is two to six capital letters, is unique within an organization (the same key may
  exist in another one) and never changes when the project is renamed. A badly formed key is
  rejected with a message saying what a valid key looks like, and a key already in use fails with
  `key_taken` and changes nothing.
- **Listing.** Projects come back ordered by key, a page at a time (`limit`, default 25, at most
  100). The response carries `response_metadata.next_cursor` while there are more, which is passed
  back as `cursor` to get the next page.
- **Deleting hides.** A deleted project is soft-deleted: it disappears from the list and `get`
  reports it as `not_found` (as it does for a project in another organization), but the row is kept
  so it can be recovered.
- **Audit trail.** Each change records who did what to which project (`project.created`,
  `project.renamed`, `project.deleted`). A rename records the name before and after, and is skipped
  when the name does not actually change.
- **Projects page.** The organization page has a Projects button that opens
  `/orgs/<slug>/projects`: a table of key and name, with a Load more button when there are more
  pages. Contributors and owners get a Create project dialog (the key is capitalised as it is typed
  and checked before sending, and a taken key is reported next to the key field) and a pencil icon
  on each row to rename. Owners also get a trash icon that asks for confirmation before deleting.
  Viewers see the list without any of those controls. Each key links to
  `/orgs/<slug>/projects/<KEY>`, which shows the project, or a "not found" page for a deleted or
  unknown one.

## Tasks

Each project holds tasks, each with a sequential key built from the project's key, such as `API-7`.

- **Methods.** `tasks.create` and `tasks.delete` (both `POST`), and `tasks.get` (by id),
  `tasks.getByKey` (by key within an organization) and `tasks.list` (a project's tasks), all `GET`.
- **Who can do what.** Every member can list and open tasks. Contributors and owners can create
  and delete them. Viewers get `permission_denied`. A project that is missing, deleted or in
  another organization is reported as `not_found`.
- **Creating.** A task needs a title (not empty, at most 200 characters). It may also have a
  description (empty by default), a priority of `low`, `medium` (default), `high` or `urgent`, an
  assignee and a due date. The assignee must be a contributor or owner of the organization,
  otherwise the request fails with `invalid_assignee` and nothing is created. New tasks start as
  to do. Choosing another starting status is not supported yet.
- **Keys.** Numbers run 1, 2, 3, ... per project, so two projects can both have a task 1. The
  project row is locked while a number is taken, so tasks created at the same moment never share
  a number and none is skipped (a test creates twenty at once and checks for exactly 1 to 20).
- **Listing.** Tasks come back newest first, a page at a time (`limit`, default 25, at most 100),
  with `response_metadata.next_cursor` while there are more.
- **Deleting hides.** A deleted task is soft-deleted: it leaves the list, and `get` and `getByKey`
  report it as `not_found`, but the row is kept so it can be recovered.
- **Events and audit trail.** Creating and deleting a task each queue a `task.created` or
  `task.deleted` event for the organization's webhooks, and record who did what to which task.
- **Tasks page.** Each project page has a Tasks button that opens
  `/orgs/<slug>/projects/<KEY>/tasks`: a table of key and title with a Load more button. Contributors
  and owners get a Create task dialog (title, description, priority, assignee and due date, with
  problems shown next to the field) and a trash icon on each row that asks for confirmation.
  Viewers see the list without those controls. Each key links to
  `/orgs/<slug>/projects/<KEY>/tasks/<KEY>-<n>`, which opens a read-only detail sheet over the
  list, or says "Task not found" for a deleted or unknown task.

## Webhooks

Organization owners register HTTPS endpoints on the org's **Webhooks** page and pick the events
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

1. Open `http://localhost:5173`, go to an org's Webhooks page and register
   `http://webhook-receiver:8080/hook` for "Task created". Paste the secret it shows into `.env`
   as `WEBHOOK_RECEIVER_SECRET`, then `docker compose --profile demo up -d webhook-receiver`.
2. Create a task. `docker compose logs -f webhook-receiver` shows
   `task.created delivery … signature OK`, and the webhook's Deliveries log shows Delivered.
3. Set `WEBHOOK_RECEIVER_STATUS=500` in `.env`, run the `up` command from step 1 again, and
   create three tasks. Each delivery is tried 3 times (`HTTP 500`) and fails; after the third
   the webhook shows Disabled. **Enable** turns it back on.

`WEBHOOK_ALLOWED_HOSTS` lets an exact `host:port` through the address rules (and allows plain
`http` for it). It is for the demo only: leave it unset in real use.

## Layout

- `backend/` — uv-managed Python project. Modules under `app/modules/` (`users`, `auth`, `registration`, `orgs`, `projects`, `tasks`, `audit`, `webhooks`,
  `health`),
  each with `domain/`, `features/` (one folder per use case) and `persistence/`; shared persistence plumbing in `app/persistence/`.
- `frontend/` — Vite app; API client generated from the backend OpenAPI schema (`make api-types`).
- `tools/webhook-receiver/` — the demo webhook receiver (standard library only).
