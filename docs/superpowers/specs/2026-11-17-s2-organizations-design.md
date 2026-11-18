# S2 — Create organizations and switch between them: design

Source: story S2 in `task-tracker-spec.md`. The master spec's architecture rules (RPC envelope, vertical slices, hexagonal DB access, import-linter contracts) and the module rules in `CLAUDE.md` apply unchanged. This document records what S2 needs and the calls made for it. Where it differs from the master spec (written before the backend was modularized), this document wins; the differences are listed under "Departures from the master spec".

Items marked **(my call)** were decided by the author of this document, not by the project owner.

## Intent

A logged-in user can create an organization and becomes its owner. A user who belongs to several organizations can switch between them in the app shell, and the app remembers which one they used last. Organizations are the tenancy boundary for everything that follows (members, projects, tasks), so S2 also lays the shared pieces every later writing slice needs: the role matrix, the `authorize` helper, the audit log and the webhook outbox.

## Goals

- Three RPC methods: `orgs.create`, `orgs.list`, `orgs.info`.
- `organizations` and `memberships` tables; the creator gets an `owner` membership in the same transaction.
- The role matrix (`permissions.py`) and `authorize` helper, used by `orgs.info` and ready for S3 onward.
- `audit_log`, `webhooks` and `webhook_deliveries` tables, plus an audit `record` and an outbox `enqueue` operation, so this and every later writing slice records side effects from the start. `orgs.create` writes an audit entry.
- Frontend: create-org dialog, org switcher in `AppShell`, `/orgs/:orgSlug` routes, last-used org remembered across reloads, `/` redirects to it.
- Meets the S2 acceptance criteria: creator becomes owner; the switcher lists only the user's orgs; another org's URL shows a not-found page (backend answers 404 `not_found`).

## Non-goals

- Adding/removing members, changing roles, `wip_limit` editing (S3). The `wip_limit` column exists (default 3, per the data model) but nothing reads or writes it yet.
- Renaming or deleting organizations.
- Webhook management methods, webhook delivery worker, and any emitted event. `orgs.create` emits no webhook event (the master spec's event table has none for orgs).
- An audit-log read method (`audit.list`) and UI.
- Org avatars, invitations by link, reserved-slug lists.

## Anti-goals

- Leaking whether an org exists to non-members: `orgs.info` for an org the caller isn't in is indistinguishable from a missing org (404 `not_found`).
- Another module reaching into `orgs`, `audit` or `webhooks` internals; cross-module calls go through `api/` only.
- A half-created org: the org, the owner membership and the audit entry commit together or not at all.
- Building webhook delivery, member management or audit reading "while we're here".

## Decisions

### Module layout (my call)

Three new modules, each following the modules rules in `CLAUDE.md`:

- `orgs` — `domain` (`Organization`, `Membership`, `Role` use `shared/domain` for the role matrix), `features/{create_org,list_my_orgs,get_org}`, `persistence` (tables, mappers, repositories, `OrgsSqlUnitOfWork`). Layered **above `users`** and independent of `auth` and `registration` (it needs nothing from them; S3 will need the users api to look up an email).
- `audit` — owns `audit_log`. Exposes `api/` with an `AuditApi.record(org_id, actor_id, action, entity_type, entity_id, changes)` frozen-types-and-protocol interface plus its FastAPI dependency. No slices yet.
- `webhooks` — owns `webhooks` and `webhook_deliveries`. Exposes `api/` with `WebhooksApi.enqueue(org_id, event, payload)`: inserts one `webhook_deliveries` row per active webhook in the org subscribed to `event`. No slices yet.

`orgs` consumes the `audit` and `webhooks` apis through its unit of work, as `auth` consumes `users`: the unit of work holds both, but each slice port lists only what that slice uses (`create_org` lists `audit`; `list_my_orgs` and `get_org` list neither). Layer order (top consumes lower): `registration → auth → users`, `orgs → {audit, webhooks, users}`, `health` independent; `audit` and `webhooks` are independent of each other. The builder updates `.importlinter` (`module-layers`, per-module `forbidden` contracts, api purity contracts), `migrations/env.py`, `bootstrap.py`, `routers.py`, and `tests/architecture/test_ports_satisfied.py` per the new-module and new-slice checklists.

`orgs.create` calls `AuditApi.record` and does **not** call `enqueue` (no event). `enqueue` is built and tested now (with webhook rows inserted directly by the test) because the master spec's definition of done requires the outbox to exist before the first writing slice that needs it; it is otherwise unused until task slices land.

### `users.me` and memberships (my call)

`users.me` currently returns `memberships: []` as a placeholder. Nothing in the frontend reads it; only five test mocks include the empty list, which the builder removes. `users` sits below `orgs` and may not import it, so it can't fill that list. **Remove `memberships` (and the `MembershipOut` placeholder) from `users.me`**; the frontend gets the user's orgs from `orgs.list`. Regenerate API types.

### Identity: id in the API, slug in the URL (my call)

Per the master spec, `orgs.info` takes `org_id` (UUID). The frontend routes by slug (`/orgs/:orgSlug`), so it resolves slug → org from the cached `orgs.list` result. A slug that isn't in the caller's list renders the not-found page without a request. The 404 `not_found` for non-members is guaranteed and tested at the API (`orgs.info` with another user's org id), and the frontend also maps a 404 from `orgs.info` to the same not-found page. The frontend has no hook usage of `orgs.info` in S2 beyond that mapping (the org page reads from the list); the method exists for the API and later stories.

### Tables (migration `0003`)

- `organizations`: `id` (UUID), `name`, `slug` (unique), timestamps.
- `memberships`: `id`, `user_id` (FK), `org_id` (FK), `role` (`owner|member|viewer`, stored as text with a check constraint), `wip_limit` (int, nullable, default 3), timestamps. Unique on (`user_id`, `org_id`).
- `audit_log`: `id`, `org_id`, `actor_id`, `action`, `entity_type`, `entity_id`, `changes` (JSONB), `created_at`.
- `webhooks`: `id`, `org_id`, `url`, `secret`, `events` (text array), `is_active`, timestamps. `webhooks` is complete per the master spec (`org_id`, `url`, `secret`, `events`, `is_active`). `webhook_deliveries.status` is one of `pending`, `in_flight`, `succeeded`, `failed` (default `pending`), `attempts` defaults to 0, and `enqueue` sets `next_attempt_at` to now. `enqueue` matches webhooks where `is_active` and the `events` array contains the event.
- `webhook_deliveries`: `id`, `webhook_id`, `event`, `payload` (JSONB), `status`, `attempts`, `next_attempt_at`, `last_error`, timestamps; index on (`status`, `next_attempt_at`).

Constraint names come from the shared naming convention. Soft-delete columns are not added to these tables in S2.

### Methods

| Method        | Verb | Arguments                         | Returns                                        | Role     | Slice          |
| ------------- | ---- | --------------------------------- | ---------------------------------------------- | -------- | -------------- |
| `orgs.create` | POST | `name`, `slug`                    | `org`                                          | any user | `create_org`   |
| `orgs.list`   | GET  | `cursor?`, `limit?`               | `orgs`, `response_metadata.next_cursor`        | any user | `list_my_orgs` |
| `orgs.info`   | GET  | `org_id`                          | `org`                                          | viewer   | `get_org`      |

`org` is `{id, name, slug, role}` where `role` is the **caller's** role in that org (my call: S3 needs it to hide the members nav, and it costs nothing now).

- **Validation (my call):** `name` 1–80 chars after trimming; `slug` 3–40 chars, lowercase letters, digits and single hyphens, no leading/trailing hyphen. Invalid → the standard validation error. Duplicate slug → 409 `slug_taken`, via the constraint-name translation in `persistence/errors.py`; the frontend maps it onto the slug field.
- **`orgs.list`:** the caller's organizations ordered by name then id, keyset-paginated with the shared helpers (default 25, max 100). Joined through memberships; returns only orgs the caller belongs to.
- **`orgs.info`:** calls `authorize(..., action="org:read", org_id=...)`. Non-member or unknown org → 404 `not_found`.
- **Handlers** take a command dataclass, the actor and the slice's port, and are framework-free. `create_org` builds the org, adds the owner membership, records the audit entry (`action="org.created"`, `entity_type="organization"`, changes = the new values), all through the unit of work, with no `commit()`.
- **Audit and outbox plumbing** is reached only through `AuditApi` / `WebhooksApi` held by the unit of work. The api implementations flush as needed and never commit.

### Permissions and `authorize`

- `shared/domain/permissions.py` encodes the role matrix from the "Permissions summary" table in `task-tracker-spec.md` (readable in the repo root; authoritative) as pure Python: `Role` and `role.can(action)`. Roles: viewer reads; member also creates/edits tasks and comments and creates/edits projects; owner also deletes projects and manages members, webhooks and the audit log. Action names are the builder's (suggested `resource:verb`, e.g. `org:read`); S2 exercises only `org:read` in tests.
- `authorize` is typed against a structural protocol (anything with `memberships.get(user_id, org_id)`), not the `orgs` unit of work, since `shared` can't import a module. Later modules that need membership checks will get it through an `OrgsApi` added in the story that first needs it (S4); not built in S2.
- `shared/http/authorization.py` provides `authorize(uow, actor, action, *, org_id=...)`: loads the caller's membership through the unit of work (`uow.memberships.get(user_id, org_id)`), returns it, raises `NotFound` when absent and `PermissionDenied` when the role can't do the action. Only the `org_id` lookup is implemented in S2; the project/task/comment/tag/webhook id forms are added by the stories that introduce those entities.

## Frontend design

- **State.** A `ui` slice holds `currentOrgSlug`, persisted to `localStorage` (wrapped in try/catch; the app works without it). Server state stays in RTK Query: `orgs.list` is a query; `orgs.create` is a mutation that invalidates the list.
- **Routes.** `/` redirects to `/orgs/<lastUsedSlug>` if that slug is in the user's list, else to the first org in the list, else shows an empty state with a "Create organization" call to action. `/orgs/:orgSlug` renders a minimal org page (org name and the caller's role) inside `AppShell`; later stories fill it. Unknown slug → the existing `NotFoundPage`. Visiting an org route sets `currentOrgSlug`.
- **Switcher.** In the `AppShell` header: a dropdown (existing shadcn `dropdown-menu`) showing the current org, listing the user's orgs, with a "Create organization" item at the bottom. Hidden/replaced by a "Create organization" button while the user has no orgs.
- **Create dialog.** shadcn `dialog` (added with `pnpm dlx shadcn@latest add dialog`), React Hook Form + zod, using the existing `FormField`. Fields: name, slug. The slug is derived from the name as the user types until they edit it by hand (my call), then no longer follows. `slug_taken` is mapped onto the slug field. On success: close the dialog, navigate to `/orgs/<slug>`, toast.
- **Tests (Vitest + RTL + MSW).** Create flow (success navigates; `slug_taken` shows on the field), switcher lists only orgs returned by `orgs.list`, `/` redirect to the remembered org and the no-org empty state, unknown slug shows the not-found page.

## Backend tests

- Handler tests with in-memory fakes of each slice port (`create_org` asserts the owner membership and the audit entry are recorded; fake `AuditApi`).
- Endpoint tests via `db_client`: create → list → info round trip; creator is `owner`; duplicate slug → 409 `slug_taken`; another user's org id on `orgs.info` → 404 `not_found`; `orgs.list` shows only the caller's orgs and paginates; unauthenticated → 401.
- Repository tests for the org/membership repositories (including unique membership) and for the audit and webhooks apis (`enqueue` creates one delivery per active, subscribed webhook and none otherwise).
- A DB test that a failure after the org insert (e.g. a failing `AuditApi` injected via dependency override) rolls back the org and membership.
- Role-matrix unit tests for `org:read` and `authorize` behavior (member of org, non-member, unknown org).
- Add each new port to `tests/architecture/test_ports_satisfied.py`; `tests/architecture/test_architecture.py` and `tests/architecture/test_wiring.py` must pass with the new modules.
- `make api-types` run and `generated.ts` committed; `orgs.list` and `orgs.info` are `GET`, so they are queries by verb and need no override.

## Departures from the master spec

- Master spec: "`audit_log`, `webhooks`, `webhook_deliveries` tables with `audit.record` and `outbox.enqueue` repository methods". Here they are separate modules reached through apis, because modules own their tables and may not share repositories.
- Master spec: `auth.me` returns `memberships`. Here `users.me` stops returning them and `orgs.list` is the source.
- Master spec: every method is `POST`. The repo now uses `GET` for reads; `orgs.list`/`orgs.info` follow the repo convention.

## Left to the builder

Exact column types and constraint names beyond those above; repository method names; how `Role`/action names are spelled; the visual design of the switcher and dialog within the existing shadcn style; the org page's placeholder content; folder placement of new frontend files (follow the `features/<name>`, `components/layout` conventions).
