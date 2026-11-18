# S2 Organizations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A logged-in user can create an organization (becoming its owner), list the organizations they belong to, switch between them in the app shell, and have the app remember the last one used.

**Architecture:** Three new backend modules: `orgs` (tables `organizations`/`memberships`, three slices), `audit` (table `audit_log`, `AuditApi.record`) and `webhooks` (tables `webhooks`/`webhook_deliveries`, `WebhooksApi.enqueue`). `orgs` reaches `audit` and `webhooks` only through their `api/` packages. The role matrix and `authorize` live in `shared`. The frontend adds a persisted `ui` slice, a create-org dialog, an `OrgSwitcher` in `AppShell`, and `/orgs/:orgSlug` routes that resolve the slug from the cached `orgs.list` result.

**Tech Stack:** FastAPI + SQLAlchemy 2.0 async + Alembic + pytest + import-linter + mypy + ruff (all via `uv`); React 19 + RTK Query (codegen) + React Hook Form + zod + shadcn `base-nova` (Base UI) + Vitest/RTL/MSW 3 (via `pnpm`).

**Spec:** `docs/superpowers/specs/2026-11-17-s2-organizations-design.md` (story S2 in `task-tracker-spec.md`; where they differ, the design doc wins).

## Global Constraints

Backend commands run from `backend/` via `uv run`; frontend commands from `frontend/` via `pnpm`; `make api-types` from the repo root. Backend paths below are relative to `backend/`, frontend paths to `frontend/`.

- Postgres must be up for DB tests: `docker compose up -d db`.
- Do NOT commit or open PRs (CLAUDE.md). Each task ends with a green checkpoint, not a commit.
- Never hand-edit `frontend/src/api/generated.ts`; regenerate with `make api-types`.
- RPC rules: methods are registered only via `rpc_method(router, "orgs.create", response_model=..., verb=...)`; reads are `GET` with arguments in the query string and no body, writes are `POST` with a JSON body; request models extend `RpcRequest`, responses extend `OkResponse`; `operationId` is lowerCamel without the dot (`orgsCreate`, `orgsList`, `orgsInfo`).
- Module rules: another module may import only `app.modules.<m>.api`; handlers/ports are framework-free (no FastAPI, SQLAlchemy, Pydantic, or any `persistence`); only `endpoint.py` imports its module's `persistence`; slices never import sibling slices; handlers, units of work and apis never call `commit()` (apis may `flush()`); inject the session only as `SessionDep`.
- Every new module is named in `.importlinter` (all existing contract module lists, a `<m>-internals-private` contract, the api types/protocol purity contract, and `module-layers`) and, if it has `persistence/tables.py`, imported in `migrations/env.py`.
- Every new slice has its router listed in `app/routers.py` and a line in `tests/architecture/test_ports_satisfied.py`.
- No SQLite. SQLAlchemy 2.0 `select()` style only. All primary keys are UUIDs.
- Validation (design doc): `name` 1–80 chars after trimming; `slug` 3–40 chars matching `^[a-z0-9]+(?:-[a-z0-9]+)*$` (uppercase is rejected, not lowercased). Duplicate slug → 409 `slug_taken`. Pagination defaults: `limit` 25, max 100.
- `ruff check`, `ruff format --check`, `mypy app tests`, `lint-imports` clean at the end of every backend task; `pnpm lint`, `pnpm typecheck`, `pnpm test` clean at the end of every frontend task.

## Review Focus

1. **Slug and name edge input:** `Acme`, `acme_inc`, `-acme`, `acme-`, `a--b`, `ac`, 41 chars, whitespace-only name, 81-char name are all rejected with 422 `invalid_arguments`, not a 500 or a created org. Test in Task 6.
2. **Concurrent create with one slug:** two users creating the same slug at once give exactly one 200 and one 409 `slug_taken`, and exactly one org row. Test in Task 6.
3. **Half-created org:** a failure in the audit write after the org insert leaves no org and no membership. Test in Task 6.
4. **Bad pagination input:** `limit=0`, `limit=101`, and a garbage or tampered `cursor` give a 4xx error envelope (`invalid_arguments` / `invalid_cursor`), never a 500. Test in Task 7.
5. **Fresh org after create / stale remembered slug / no storage:** navigating to the new org right after `orgs.create` must not flash the not-found page while the list refetches; a remembered slug that is no longer in the list falls back to the first org; a throwing `localStorage` must not break the app. Tests in Tasks 10 and 13.

---

### Task 1: Role matrix and `authorize`

**Files:**
- Create: `app/shared/domain/permissions.py`, `app/shared/http/authorization.py`, `app/shared/domain/tests/test_permissions.py`, `app/shared/http/tests/test_authorization.py`

**Interfaces:**
- Produces (`permissions.py`): `class Role(StrEnum)` with `OWNER="owner"`, `MEMBER="member"`, `VIEWER="viewer"`; `class Action(StrEnum)` with `ORG_READ="org:read"`, `TASK_WRITE="task:write"`, `COMMENT_WRITE="comment:write"`, `PROJECT_WRITE="project:write"`, `PROJECT_DELETE="project:delete"`, `ORG_MANAGE="org:manage"` (members, webhooks, audit log); method `Role.can(self, action: Action) -> bool`. Matrix (master spec "Permissions summary"): viewer → `ORG_READ`; member → viewer's plus `TASK_WRITE`, `COMMENT_WRITE`, `PROJECT_WRITE`; owner → every action.
- Produces (`authorization.py`): `class HasRole(Protocol)` with read-only `role: Role`; `class MembershipsLookup(Protocol)` with `async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> HasRole | None`; `class HasMemberships(Protocol)` with read-only property `memberships -> MembershipsLookup`; `async def authorize(uow: HasMemberships, actor: Actor, action: Action, *, org_id: uuid.UUID) -> HasRole`. Raises `NotFound("organization")` when the caller has no membership, `PermissionDenied` when the role cannot do the action; otherwise returns the membership.

- [ ] **Step 1: Write failing tests.** `app/shared/domain/tests/test_permissions.py`: parametrized over (role, action) asserting the matrix above exactly (viewer can only `ORG_READ`; member cannot `PROJECT_DELETE` or `ORG_MANAGE`; owner can all). `app/shared/http/tests/test_authorization.py` with an in-memory fake memberships lookup: `test_member_returns_membership`, `test_non_member_is_not_found` (`NotFound`, code `not_found`), `test_unknown_org_is_not_found_with_same_message_as_non_member` (message equality, so existence isn't leaked), `test_viewer_denied_manage_is_permission_denied`.
- [ ] **Step 2: Run** `uv run pytest app/shared/domain/tests/test_permissions.py app/shared/http/tests/test_authorization.py -v`. Expected: FAIL (modules missing).
- [ ] **Step 3: Implement** the Interfaces. `Role.can` looks up a module-level `dict[Role, frozenset[Action]]`.
- [ ] **Step 4: Run** the same command plus `uv run lint-imports`. Expected: PASS (`shared` imports no module).
- [ ] **Step 5: Checkpoint:** `uv run ruff check && uv run ruff format --check && uv run mypy app tests`.

---

### Task 2: Schema, entities and module skeletons

**Files:**
- Create: `app/modules/{orgs,audit,webhooks}/__init__.py`; `app/modules/orgs/domain/{__init__,organization,membership}.py`; `app/modules/audit/domain/{__init__,audit_entry}.py`; `app/modules/webhooks/domain/{__init__,webhook,webhook_delivery}.py`; for each of the three modules `persistence/{__init__,tables,mappers}.py`; `migrations/versions/<date>_0003_organizations_memberships_audit_webhooks.py`; `app/modules/orgs/persistence/tests/{__init__,conftest,test_schema}.py`
- Modify: `app/bootstrap.py`, `migrations/env.py`, `.importlinter`, `tests/helpers/factories.py`, `tests/helpers/db.py`

**Interfaces:**
- Consumes: `Role` (Task 1); `app.persistence.metadata.{metadata, mapper_registry, timestamps}`; the `User` entity/`users` table pattern (`app/modules/users/domain/user.py`, `persistence/{tables,mappers}.py`) — new entities follow its style (plain class, optional `id`/timestamps kwargs, `id` defaults to `uuid.uuid4()`).
- Produces (entities; all fields are constructor args in this order, then optional `id`, `created_at`, `updated_at`):
  - `Organization(name: str, slug: str)`; `Membership(user_id: uuid.UUID, org_id: uuid.UUID, role: Role, wip_limit: int | None = 3)`; `AuditEntry(org_id, actor_id, action: str, entity_type: str, entity_id: uuid.UUID, changes: dict[str, Any])` (no `updated_at`); `Webhook(org_id, url: str, secret: str, events: list[str], is_active: bool = True)`; `class DeliveryStatus(StrEnum)` `PENDING|IN_FLIGHT|SUCCEEDED|FAILED` (values lowercase with underscore: `pending`, `in_flight`, `succeeded`, `failed`); `WebhookDelivery(webhook_id, event: str, payload: dict[str, Any], status: DeliveryStatus = PENDING, attempts: int = 0, next_attempt_at: datetime | None = None, last_error: str | None = None)`.
  - Tables (names exact): `organizations`, `memberships`, `audit_log`, `webhooks`, `webhook_deliveries`, per the design doc's "Tables" section. Constraint names come from the naming convention and must be: `uq_organizations_slug`, `uq_memberships_user_id_org_id`, `ck_memberships_role` (role in `owner|member|viewer`), index `ix_webhook_deliveries_status_next_attempt_at` on (`status`, `next_attempt_at`), FKs to `users.id` / `organizations.id` / `webhooks.id` by string name (no cross-module imports). `memberships.wip_limit` nullable with server default 3. `webhook_deliveries.status` server default `pending`, `attempts` server default 0, `next_attempt_at` not null server default `now()`. `audit_log` has `created_at` only and an index on (`org_id`, `created_at`).
  - Test helpers in `tests/helpers/factories.py`: `make_organization(**overrides) -> Organization` (unique slug via `uuid4().hex[:12]`), `make_membership(user_id, org_id, role=Role.OWNER, **overrides)`; in `tests/helpers/db.py`: `async insert_organization(session, **overrides) -> Organization`, `async insert_membership(session, user_id, org_id, role=Role.OWNER) -> Membership`, `async insert_webhook(session, org_id, events, is_active=True) -> Webhook` (each adds and flushes).

- [ ] **Step 1: Write failing tests** in `orgs/persistence/tests/test_schema.py` (copy the `session` fixture from `users/persistence/tests/conftest.py` into this folder's `conftest.py`; `pytestmark = pytest.mark.db`): `test_duplicate_slug_violates_uq_organizations_slug` (assert `IntegrityError` and the constraint name `uq_organizations_slug`, read as `session.py`/`errors.py` read it); `test_duplicate_membership_rejected` (constraint `uq_memberships_user_id_org_id`); `test_role_check_rejects_unknown_role` (insert a row with `role='admin'` via raw SQL → `ck_memberships_role`); `test_membership_wip_limit_defaults_to_3`; `test_delivery_defaults` (insert a webhook + delivery with only required columns → status `pending`, attempts 0, `next_attempt_at` not null); `test_audit_entry_round_trips_json_changes`.
- [ ] **Step 2: Run** `uv run pytest app/modules/orgs/persistence/tests/test_schema.py -v`. Expected: FAIL (imports missing).
- [ ] **Step 3: Implement** the entities, tables, mappers (each `start_mappers()` idempotent like users'), and wire: `bootstrap.start_mappers` calls all three; `migrations/env.py` imports the three `persistence.tables` modules; `.importlinter` gets the three modules in every existing module-list contract, a `<m>-internals-private` contract each, and api purity entries for `app.modules.audit.api.protocol` and `app.modules.webhooks.api.protocol` (create these two files as empty-protocol stubs `class AuditApi(Protocol): ...` / `class WebhooksApi(Protocol): ...` in `api/protocol.py` and `api/__init__.py` re-exporting them, so the contracts resolve; Tasks 3–4 fill them). `module-layers` becomes three lines of siblings, top to bottom: `app.modules.registration | app.modules.orgs`, then `app.modules.auth | app.modules.audit | app.modules.webhooks`, then `app.modules.users`.
- [ ] **Step 4: Generate the migration:** `uv run alembic revision --autogenerate -m "organizations memberships audit webhooks" --rev-id 0003`; review it so it matches the Interfaces exactly (autogenerate misses nothing here, but check `server_default`s, the check constraint, the JSONB/ARRAY types and `downgrade()` dropping in reverse FK order). Then `uv run alembic upgrade head && uv run alembic check`. Expected: upgrade clean; `check` reports no new operations.
- [ ] **Step 5: Run** `uv run pytest app/modules/orgs/persistence/tests/test_schema.py tests/architecture/test_architecture.py tests/architecture/test_wiring.py -v` and `uv run lint-imports`. Expected: PASS.
- [ ] **Step 6: Checkpoint:** full lint/type commands (Global Constraints) and `uv run pytest -q` (all previously passing tests still pass).

---

### Task 3: `audit` api

**Files:**
- Modify: `app/modules/audit/api/{__init__,protocol}.py`
- Create: `app/modules/audit/api/dependencies.py`, `app/modules/audit/persistence/repository.py`, `app/modules/audit/api/tests/{__init__,conftest,test_api}.py`

**Interfaces:**
- Produces: `AuditApi.record(self, *, org_id: uuid.UUID, actor_id: uuid.UUID, action: str, entity_type: str, entity_id: uuid.UUID, changes: dict[str, Any]) -> None` (framework-free Protocol, re-exported from `app.modules.audit.api`); `SqlAuditApi(session: AsyncSession)` in `dependencies.py` adding an `AuditEntry` via `SqlAuditRepository.add` and `flush()`ing, never committing; `get_audit_api(session: SessionDep) -> AuditApi`.

- [ ] **Step 1: Write failing tests** (`conftest.py` copies the `session` fixture from `auth/api/tests/conftest.py`): `test_record_inserts_row_with_fields` (insert user + org via `tests/helpers/db.py`, call `record`, select from `audit_log`: all fields and `changes` equal what was passed, `created_at` set); `test_record_does_not_commit` (call `record`, `await session.rollback()`, a count of `audit_log` rows for that org is 0).
- [ ] **Step 2: Run** `uv run pytest app/modules/audit -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces.
- [ ] **Step 4: Run** `uv run pytest app/modules/audit tests/architecture/test_architecture.py -v && uv run lint-imports && uv run mypy app tests`. Expected: PASS.

---

### Task 4: `webhooks` api (outbox enqueue)

**Files:**
- Modify: `app/modules/webhooks/api/{__init__,protocol}.py`
- Create: `app/modules/webhooks/api/dependencies.py`, `app/modules/webhooks/persistence/repositories/{__init__,webhooks,deliveries}.py`, `app/modules/webhooks/api/tests/{__init__,conftest,test_api}.py`

**Interfaces:**
- Produces: `WebhooksApi.enqueue(self, *, org_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None`; `SqlWebhooksApi(session)` inserts one `WebhookDelivery` (status `pending`, `next_attempt_at` = DB `now()`) for each webhook in `org_id` that is active and whose `events` array contains `event`, then flushes; `get_webhooks_api(session: SessionDep) -> WebhooksApi`. Repository: `SqlWebhookRepository.list_active_for_event(org_id, event) -> list[Webhook]` (use the Postgres array `contains` operator), `SqlDeliveryRepository.add(delivery)`.

- [ ] **Step 1: Write failing tests** using `insert_webhook`: `test_enqueue_creates_delivery_per_subscribed_active_webhook` (two matching webhooks → two deliveries, payload and event stored, status `pending`); `test_enqueue_skips_inactive_webhooks`; `test_enqueue_skips_webhooks_not_subscribed_to_event`; `test_enqueue_skips_other_orgs`; `test_enqueue_with_no_webhooks_is_a_no_op` (no rows, no error).
- [ ] **Step 2: Run** `uv run pytest app/modules/webhooks -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces.
- [ ] **Step 4: Run** `uv run pytest app/modules/webhooks -v && uv run lint-imports && uv run mypy app tests`. Expected: PASS.

---

### Task 5: `orgs` repositories and unit of work

**Files:**
- Create: `app/modules/orgs/domain/org_with_role.py`, `app/modules/orgs/persistence/repositories/{__init__,organizations,memberships}.py`, `app/modules/orgs/persistence/unit_of_work.py`, `app/modules/orgs/persistence/tests/{test_organizations_repository,test_memberships_repository}.py`
- Modify: `app/persistence/errors.py` (add `"uq_organizations_slug": ("slug_taken", "That slug is already taken.")` to `KNOWN_CONSTRAINTS`)

**Interfaces:**
- Consumes: `encode_cursor`/`decode_cursor`/`after` from `app/persistence/keyset.py`; `AuditApi`, `get_audit_api` (Task 3); `WebhooksApi`, `get_webhooks_api` (Task 4).
- Produces:
  - `@dataclass(frozen=True) class OrgWithRole: org: Organization; role: Role` (`orgs/domain/org_with_role.py`).
  - `SqlOrganizationRepository(session)`: `add(org: Organization) -> None`; `async get(org_id: uuid.UUID) -> Organization | None`; `async list_for_user(user_id: uuid.UUID, cursor: str, limit: int) -> tuple[list[OrgWithRole], str]` — orgs the user has a membership in, ordered by (`name`, `id`) ascending, keyset-paginated (fetch `limit + 1`); returns the next cursor, or `""` on the last page. An undecodable cursor raises `DomainValidationError("invalid_cursor", ...)` (that is what `decode_cursor` does).
  - `SqlMembershipRepository(session)`: `add(m: Membership) -> None`; `async get(user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None`.
  - `OrgsSqlUnitOfWork(session, audit: AuditApi, webhooks: WebhooksApi)` with attributes `organizations`, `memberships`, `audit`, `webhooks`; `get_uow(session: SessionDep, audit: AuditApi = Depends(get_audit_api), webhooks: WebhooksApi = Depends(get_webhooks_api)) -> OrgsSqlUnitOfWork`.

- [ ] **Step 1: Write failing tests** (DB, `uow` fixture in `orgs/persistence/tests/conftest.py` building `OrgsSqlUnitOfWork` with `SqlAuditApi(session)` and `SqlWebhooksApi(session)`): `test_get_returns_org_or_none`; `test_membership_get_returns_role_or_none`; `test_list_for_user_only_returns_orgs_user_belongs_to` (two users, three orgs); `test_list_for_user_orders_by_name_then_id`; `test_list_for_user_paginates` (5 orgs, `limit=2` → pages of 2, 2, 1; last cursor `""`; no overlaps or gaps); `test_list_for_user_rejects_garbage_cursor` (`DomainValidationError`, code `invalid_cursor`); `test_list_for_user_includes_the_users_role_per_org`.
- [ ] **Step 2: Run** `uv run pytest app/modules/orgs/persistence -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces. Use `select()` joins on `memberships`; cursor values are `[org.name, str(org.id)]`.
- [ ] **Step 4: Run** `uv run pytest app/modules/orgs/persistence tests -q && uv run lint-imports && uv run mypy app tests`. Expected: PASS.

---

### Task 6: `orgs.create` (`create_org` slice)

**Files:**
- Create: `app/modules/orgs/features/{__init__.py,create_org/{__init__,endpoint,schemas,handler,ports}.py}`, `app/modules/orgs/features/create_org/tests/{__init__,test_handler,test_endpoint,test_atomicity}.py`
- Modify: `app/shared/http/schemas.py` (add `OrgOut`), `app/routers.py`, `tests/architecture/test_ports_satisfied.py`

**Interfaces:**
- Consumes: `OrgsSqlUnitOfWork`/`get_uow` (Task 5), `Role`, `Action`, `Actor`, `current_actor`, `rpc_method`.
- Produces:
  - `shared/http/schemas.py`: `class OrgOut(BaseModel)`: `id: uuid.UUID`, `name: str`, `slug: str`, `role: Role`. (Lives in shared because three slices use it.)
  - `schemas.py`: `OrgsCreateRequest(RpcRequest)` with `name` (trimmed, 1–80) and `slug` (3–40, the pattern in Global Constraints); `OrgsCreateResponse(OkResponse)` with `org: OrgOut`.
  - `ports.py`: `OrganizationsPort.add(org)`, `MembershipsPort.add(m)`, `AuditPort.record(*, org_id, actor_id, action, entity_type, entity_id, changes) -> None`; `CreateOrgUoW` Protocol with read-only properties `organizations`, `memberships`, `audit`.
  - `handler.py`: `@dataclass(frozen=True) class CreateOrg: name: str; slug: str`; `async def handle(cmd: CreateOrg, actor: Actor, uow: CreateOrgUoW) -> OrgWithRole`. Adds the `Organization`, adds a `Membership(actor.user_id, org.id, Role.OWNER)`, and records the audit entry `action="org.created"`, `entity_type="organization"`, `entity_id=org.id`, `changes={"after": {"name": ..., "slug": ...}}`. No `commit()`.
  - `endpoint.py`: `POST orgs.create` (`operationId` `orgsCreate`), `Depends(current_actor)` and `Depends(get_uow)`; returns `OrgsCreateResponse`.

- [ ] **Step 1: Write failing tests.**
  - `test_handler.py` with in-memory fakes of the three ports: `test_creates_org_and_owner_membership` (membership role `OWNER`, `wip_limit` 3, `user_id == actor.user_id`, `org_id == org.id`); `test_records_one_audit_entry` (exact `action`/`entity_type`/`changes`/`actor_id`).
  - `test_endpoint.py` (`db_client`, bearer helper as in `users/features/me/tests/test_endpoint.py`, users made with `auth.register`): `test_create_returns_org_with_owner_role` (200, `org.role == "owner"`, `slug`/`name` echoed, name trimmed); `test_duplicate_slug_is_409_slug_taken`; `test_requires_auth_401`; **Review Focus 1:** parametrized invalid bodies → 422 `invalid_arguments`: slugs `Acme`, `acme_inc`, `-acme`, `acme-`, `a--b`, `ac`, `"a"*41`; names `""`, `"   "`, `"x"*81`; and an unknown field.
  - `test_atomicity.py`: **Review Focus 3** `test_audit_failure_rolls_back_org_and_membership` (override `get_audit_api` through `app.dependency_overrides` with an api whose `record` raises `DomainValidationError("audit_failed", "x")`; response 409; a fresh session finds no org with that slug and no membership); **Review Focus 2** `test_concurrent_create_same_slug_yields_one_winner` (two registered users, `asyncio.gather` of two `orgs.create` calls with the same slug: statuses sorted are `[200, 409]`, loser `error == "slug_taken"`, exactly one org row).
- [ ] **Step 2: Run** `uv run pytest app/modules/orgs/features/create_org -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces; add the router to `ROUTERS` and `_create: CreateOrgUoW = cast(OrgsSqlUnitOfWork, None)` to `test_ports_satisfied.py`. A slug conflict surfaces at flush inside the request, which `get_session` already translates to `slug_taken` via `KNOWN_CONSTRAINTS`; confirm with the test rather than catching it in the handler.
- [ ] **Step 4: Run** `uv run pytest app/modules/orgs -v && uv run pytest tests -q && uv run lint-imports && uv run mypy app tests`. Expected: PASS (including `test_every_api_route_follows_the_rpc_convention`).

---

### Task 7: `orgs.list` (`list_my_orgs` slice)

**Files:**
- Create: `app/modules/orgs/features/list_my_orgs/{__init__,endpoint,schemas,handler,ports}.py`, `.../tests/{__init__,test_handler,test_endpoint}.py`
- Modify: `app/routers.py`, `tests/architecture/test_ports_satisfied.py`

**Interfaces:**
- Consumes: `OrgOut` (Task 6), `PagedRequest`/`ResponseMetadata` from `app/shared/http/pagination.py`, `OrgWithRole` (Task 5).
- Produces:
  - `schemas.py`: `OrgsListRequest(PagedRequest)` (`cursor: str = ""`, `limit` 1–100 default 25); `OrgsListResponse(OkResponse)` with `orgs: list[OrgOut]` and `response_metadata: ResponseMetadata`.
  - `ports.py`: `OrganizationsPort.list_for_user(user_id, cursor, limit) -> tuple[list[OrgWithRole], str]`; `ListMyOrgsUoW` with property `organizations`.
  - `handler.py`: `@dataclass(frozen=True) class ListMyOrgs: cursor: str; limit: int`; `async def handle(cmd: ListMyOrgs, actor: Actor, uow: ListMyOrgsUoW) -> tuple[list[OrgWithRole], str]`.
  - `endpoint.py`: `GET orgs.list` (`orgsList`); the request model is bound as query parameters with `Annotated[OrgsListRequest, Query()]` (verify the generated OpenAPI lists `cursor` and `limit` as query parameters and no request body).

- [ ] **Step 1: Write failing tests.** `test_handler.py` with a fake `organizations` port: passes cursor/limit through and returns its result. `test_endpoint.py` (`db_client`): `test_lists_only_orgs_the_caller_belongs_to` (user A creates `a-one`, user B creates `b-one`; A's list is exactly `["a-one"]`, with `role: "owner"`); `test_orders_by_name`; `test_paginates_with_next_cursor` (create 3 orgs, `limit=1`, follow `response_metadata.next_cursor` until `""`, collecting all three once); `test_empty_list_for_new_user` (`orgs == []`, `next_cursor == ""`); `test_requires_auth_401`; `test_post_is_405`; **Review Focus 4:** `limit=0` and `limit=101` → 422 `invalid_arguments`, `cursor=%%%garbage` → 4xx with `error == "invalid_cursor"`.
- [ ] **Step 2: Run** `uv run pytest app/modules/orgs/features/list_my_orgs -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces; register the router and port line (`_list_orgs: ListMyOrgsUoW = cast(OrgsSqlUnitOfWork, None)`).
- [ ] **Step 4: Run** `uv run pytest -q && uv run lint-imports && uv run mypy app tests`. Expected: PASS.

---

### Task 8: `orgs.info` (`get_org` slice)

**Files:**
- Create: `app/modules/orgs/features/get_org/{__init__,endpoint,schemas,handler,ports}.py`, `.../tests/{__init__,test_handler,test_endpoint}.py`
- Modify: `app/routers.py`, `tests/architecture/test_ports_satisfied.py`

**Interfaces:**
- Consumes: `authorize`, `Action.ORG_READ` (Task 1); `OrgOut` (Task 6).
- Produces:
  - `schemas.py`: `OrgsInfoRequest(RpcRequest)` with `org_id: uuid.UUID`; `OrgsInfoResponse(OkResponse)` with `org: OrgOut`.
  - `ports.py`: `OrganizationsPort.get(org_id) -> Organization | None`; `MembershipsPort.get(user_id, org_id) -> Membership | None`; `GetOrgUoW` with properties `organizations`, `memberships` (the latter is also what `authorize` reads).
  - `handler.py`: `@dataclass(frozen=True) class GetOrg: org_id: uuid.UUID; role: Role`; `async def handle(cmd: GetOrg, uow: GetOrgUoW) -> OrgWithRole` (raises `NotFound("organization")` if the org row is gone).
  - `endpoint.py`: `GET orgs.info` (`orgsInfo`); calls `membership = await authorize(uow, actor, Action.ORG_READ, org_id=body.org_id)` first, then `handler.handle(GetOrg(body.org_id, membership.role), uow)`.

- [ ] **Step 1: Write failing tests.** `test_handler.py` (fake ports): returns org with the given role; `NotFound` when missing. `test_endpoint.py` (`db_client`): `test_member_gets_org_and_own_role`; `test_viewer_member_can_read` (insert a viewer membership with `tests/helpers/db.py` helpers, role in response is `viewer`); `test_non_member_gets_404_not_found` (acceptance criterion: user B asks for user A's org id → 404 `not_found`); `test_unknown_org_id_is_indistinguishable_from_non_member` (same status, `error` and `message`); `test_requires_auth_401`; `test_invalid_uuid_is_422`.
- [ ] **Step 2: Run** `uv run pytest app/modules/orgs/features/get_org -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces; register router and port line.
- [ ] **Step 4: Run** `uv run pytest -q && uv run lint-imports && uv run mypy app tests`. Expected: PASS.

---

### Task 9: Drop `memberships` from `users.me`; regenerate API types

**Files:**
- Modify: `app/modules/users/features/me/{schemas,endpoint}.py`, `app/modules/users/features/me/tests/test_endpoint.py`, `frontend/src/auth/useBootstrapAuth.test.tsx`, `frontend/src/api/baseQueryWithReauth.test.ts` (remove `memberships: []` from the five mocked `users.me` bodies)
- Regenerate: `backend/openapi.json`, `frontend/src/api/generated.ts`

**Interfaces:**
- Produces: `UsersMeResponse(OkResponse)` with only `user: UserOut` (delete `MembershipOut`). Generated hooks `useOrgsListQuery`, `useOrgsInfoQuery`, `useOrgsCreateMutation` and types `OrgOut`, `OrgsListApiArg` (`{cursor?, limit?}`), `OrgsCreateApiArg` (`{orgsCreateRequest}`), `OrgsInfoApiArg` (`{orgId}`).

- [ ] **Step 1: Update the test first:** in `test_endpoint.py`, replace `test_me_returns_user_and_empty_memberships` with `test_me_returns_user_only` asserting `"memberships" not in body`.
- [ ] **Step 2: Run** `uv run pytest app/modules/users/features/me -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the schema/endpoint change (remove the S1 placeholder comment too); drop `memberships: []` from the five frontend mocks.
- [ ] **Step 4: Run `make api-types`** from the repo root. Expected: `generated.ts` gains the three orgs endpoints and `OrgOut`, loses `MembershipOut`/`memberships`, and `orgsList`/`orgsInfo` are queries by verb (no regex change needed in `openapi-config.ts`). Check `git diff --stat` shows only those two generated files plus the edits above.
- [ ] **Step 5: Run** `uv run pytest -q` and, from `frontend/`, `pnpm typecheck && pnpm test`. Expected: PASS.

---

### Task 10: `ui` slice, cache tags, default MSW handler

**Files:**
- Create: `src/ui/uiSlice.ts`, `src/ui/uiSlice.test.ts`
- Modify: `src/app/store.ts`, `src/api/baseApi.ts` (`tagTypes: ['Orgs']`), `src/api/enhanced.ts`, `src/test/server.ts`, `src/test/setup.ts`

**Interfaces:**
- Produces (`uiSlice.ts`): `UiState = { currentOrgSlug: string | null }`; actions `setCurrentOrgSlug(slug: string)`; the reducer also resets `currentOrgSlug` to `null` on `clearSession`; `uiReducer`; `selectCurrentOrgSlug(s: { ui: UiState }) => string | null`; `readStoredOrgSlug(): string | null` and `persistCurrentOrgSlug(store)` (subscribes to the store and writes `currentOrgSlug` to `localStorage` under key `tracker.currentOrgSlug`, removing the key when null). Every storage access is wrapped in try/catch; the initial state is `readStoredOrgSlug()`.
- Produces (`enhanced.ts`): `api = generatedApi.enhanceEndpoints({ addTagTypes: ['Orgs'], endpoints: { orgsList: { providesTags: ['Orgs'] }, orgsCreate: { invalidatesTags: ['Orgs'] } } })`; exports `useOrgsListQuery`, `useOrgsInfoQuery`, `useOrgsCreateMutation` alongside the existing hooks.
- Produces (`server.ts`): a default handler `http.get('/api/orgs.list', ...)` returning `{ ok: true, orgs: [], response_metadata: { next_cursor: '' } }` so existing tests that render `/` keep passing. `setup.ts` clears `localStorage` after each test.

- [ ] **Step 1: Write failing tests** in `uiSlice.test.ts`: `test_initial_state_reads_stored_slug` (set the key, build via a fresh import/`makeStore`, expect the slug); `test_set_current_org_slug_updates_state`; `test_clear_session_resets_slug`; `test_store_persists_slug_changes` (dispatch → `localStorage.getItem(key)`; dispatch `clearSession()` → key removed); **Review Focus 5** `test_throwing_localStorage_does_not_break_store` (stub `Storage.prototype.getItem`/`setItem` to throw; `makeStore()` and a dispatch must not throw; state still updates).
- [ ] **Step 2: Run** `pnpm vitest run src/ui/uiSlice.test.ts`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces; add `ui: uiReducer` to `makeStore` and call `persistCurrentOrgSlug(store)` inside it.
- [ ] **Step 4: Run** `pnpm test && pnpm lint && pnpm typecheck`. Expected: PASS (all prior frontend tests unaffected).

---

### Task 11: Slug helper, form schema and create-org dialog

**Files:**
- Create: `src/features/orgs/{slug.ts,slug.test.ts,schemas.ts,CreateOrgDialog.tsx,CreateOrgDialog.test.tsx}`, `src/components/ui/dialog.tsx` (via `pnpm dlx shadcn@latest add dialog`; base-nova uses the `render` prop, not `asChild`)

**Interfaces:**
- Consumes: `useOrgsCreateMutation` (Task 10), `apiError`, `FormField`, `useAppDispatch`/`setCurrentOrgSlug`.
- Produces:
  - `slug.ts`: `slugify(name: string): string` — NFKD-normalize and strip diacritics, lowercase, replace runs of non-`[a-z0-9]` with `-`, trim leading/trailing `-`, cut to 40 chars then re-trim a trailing `-`. Tests: `"Acme Inc."→"acme-inc"`, `"  Café  Déjà vu "→"cafe-deja-vu"`, `"***"→""`, 60-char input is ≤40 chars with no trailing hyphen.
  - `schemas.ts`: `createOrgSchema` (zod): `name` trimmed 1–80 ("Name is required"), `slug` 3–40 matching the backend pattern ("Use lowercase letters, numbers and single hyphens"); `type CreateOrgValues`.
  - `CreateOrgDialog.tsx`: `CreateOrgDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void })`. Fields `Name` and `Slug` (labels exactly `Name`, `Slug`), submit button `Create organization`. The slug follows `slugify(name)` while untouched; once the user types in the slug field it stops following. On success: `unwrap()`, dispatch `setCurrentOrgSlug(slug)`, `onOpenChange(false)`, `navigate('/orgs/<slug>')`, `toast.success`. `slug_taken` → field error "That slug is already taken" on `slug`; other errors → form-level `role="alert"` "Something went wrong. Please try again."; the dialog resets its fields when closed.

- [ ] **Step 1: Write failing tests:** the `slugify` cases above; `CreateOrgDialog.test.tsx` (render via `renderApp(['/'])` plus MSW; open the dialog from the empty-state button added in Task 13 is not available yet, so render the dialog directly inside `Provider` + `MemoryRouter` using a small local wrapper in the test): `test_slug_follows_name_until_edited` (type "Acme Inc" → slug input value `acme-inc`; edit slug to `acme`; change name → slug stays `acme`); `test_submit_posts_and_navigates` (MSW `POST /api/orgs.create` asserts body `{name:"Acme Inc", slug:"acme-inc"}`, returns an org with role owner; router location becomes `/orgs/acme-inc`; `onOpenChange(false)` called); `test_slug_taken_shows_field_error` (409 `slug_taken` → "That slug is already taken" under Slug, dialog stays open); `test_client_validation_blocks_bad_slug` (slug `Bad_Slug` shows the pattern message and sends no request).
- [ ] **Step 2: Run** `pnpm vitest run src/features/orgs`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces (add the shadcn dialog first with the command above).
- [ ] **Step 4: Run** `pnpm vitest run src/features/orgs && pnpm lint && pnpm typecheck`. Expected: PASS.

---

### Task 12: `OrgSwitcher` in `AppShell`

**Files:**
- Create: `src/components/layout/OrgSwitcher.tsx`, `src/components/layout/OrgSwitcher.test.tsx`
- Modify: `src/components/layout/AppShell.tsx`

**Interfaces:**
- Consumes: `useOrgsListQuery({ limit: 100 })` (one page of up to 100; paging the switcher is a non-goal), `selectCurrentOrgSlug`, `CreateOrgDialog`.
- Produces: `OrgSwitcher()` rendered in the `AppShell` header between the title and `UserMenu`. With orgs: a `DropdownMenu` whose trigger shows the current org's name (the org whose slug matches `currentOrgSlug`, else the text `Select organization`), items per org (name; selecting navigates to `/orgs/<slug>`), a separator and a `Create organization` item that opens `CreateOrgDialog`. With zero orgs (loaded): a `Create organization` button opening the same dialog. While loading: a `Skeleton`; on error: renders nothing.

- [ ] **Step 1: Write failing tests** (`renderApp(['/'])`, MSW `orgs.list`): `test_lists_only_orgs_returned_by_the_api` (two orgs; open the menu; exactly those two names plus the create item); `test_selecting_an_org_navigates` (router path `/orgs/beta`); `test_create_item_opens_dialog` (heading/field `Name` appears); `test_button_when_user_has_no_orgs` (empty list → a `Create organization` button, no menu trigger); `test_trigger_shows_current_org_name` (store preset `setCurrentOrgSlug('beta')` → trigger text is that org's name).
- [ ] **Step 2: Run** `pnpm vitest run src/components/layout/OrgSwitcher.test.tsx`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces and mount it in `AppShell`.
- [ ] **Step 4: Run** `pnpm test && pnpm lint && pnpm typecheck`. Expected: PASS.

---

### Task 13: Org routes, `/` redirect and empty state

**Files:**
- Create: `src/features/orgs/OrgPage.tsx`, `src/features/orgs/OrgPage.test.tsx`
- Modify: `src/app/router.tsx`, `src/features/home/HomePage.tsx`, `src/features/home/HomePage.test.tsx`

**Interfaces:**
- Consumes: `useOrgsListQuery`, `selectCurrentOrgSlug`, `setCurrentOrgSlug`, `NotFoundPage`, `CreateOrgDialog`.
- Produces:
  - Route `{ path: 'orgs/:orgSlug', element: <OrgPage /> }` inside the `AppShell` children, before the `*` catch-all.
  - `OrgPage()`: resolves `orgSlug` against `useOrgsListQuery({ limit: 100 })`. Loading (including a refetch that has not yet produced the slug, i.e. `isFetching` while the slug is absent) → `Skeleton`; found → dispatches `setCurrentOrgSlug(slug)` in an effect and renders the org's name as `<h1>` plus `Your role: <role>`; settled and absent → `NotFoundPage`; query error → a `role="alert"` message.
  - `HomePage()`: while the list loads, a `Skeleton`; with orgs → `<Navigate to="/orgs/<slug>" replace />` where slug is the stored `currentOrgSlug` if that org is in the list, else the first org; with zero orgs → the existing API-status block, the text `You are not in any organization yet.`, and a `Create organization` button opening `CreateOrgDialog`.

- [ ] **Step 1: Write failing tests.** `OrgPage.test.tsx` (`renderApp(['/orgs/acme'])`): `test_renders_org_name_and_role`; `test_remembers_visited_org` (store `ui.currentOrgSlug === 'acme'` and `localStorage` has it); `test_unknown_slug_shows_not_found` (acceptance criterion: slug absent from the list → "Page not found"); **Review Focus 5** `test_new_org_does_not_flash_not_found_while_list_refetches` (first `orgs.list` response empty, then after `orgs.create` the second includes the org; create via the dialog from the empty state at `/` and assert "Page not found" never appears during the transition, using `queryByText` checks between `waitFor`s and a delayed second list response). `HomePage.test.tsx`: keep the three existing tests (they run against the default empty-list handler); add `test_redirects_to_last_used_org` (stored slug `beta` in list → router path `/orgs/beta`), `test_stale_remembered_slug_falls_back_to_first_org` (stored `gone` not in list → first org), `test_redirects_to_first_org_when_nothing_remembered`, `test_empty_state_offers_create` (zero orgs → text and button; clicking opens the dialog).
- [ ] **Step 2: Run** `pnpm vitest run src/features/orgs/OrgPage.test.tsx src/features/home`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces.
- [ ] **Step 4: Run** `pnpm test && pnpm lint && pnpm typecheck && pnpm build`. Expected: PASS.

---

### Task 14: Whole-suite verification and browser check

**Files:**
- Modify: `README.md` only if the spec's "architecturally notable" bar is met (new modules `orgs`/`audit`/`webhooks`: add one line to the module list wherever `users`/`auth`/`registration` are listed in the root or backend README; skip if none lists them).

- [ ] **Step 1: Backend:** `docker compose up -d db`, then `uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports`. Expected: all green; `uv run alembic upgrade head && uv run alembic check` clean.
- [ ] **Step 2: Frontend:** `pnpm lint && pnpm typecheck && pnpm test && pnpm build`. Expected: all green.
- [ ] **Step 3: Contract drift:** `make api-types && git status --short`. Expected: no changes to `openapi.json` or `generated.ts` beyond what Task 9 left.
- [ ] **Step 4: Browser check** (run skill: backend `uv run uvicorn app.main:app --reload`, frontend `pnpm dev`): register and log in; `/` shows the empty state; create "Acme Inc" (slug auto-fills `acme-inc`) and land on `/orgs/acme-inc` as owner; reload and confirm still on the org; create a second org and switch with the switcher; log in as a second user in a private window and confirm the switcher is empty and `/orgs/acme-inc` shows "Page not found"; a direct `GET /api/orgs.info?org_id=<acme id>` with that user's token returns 404 `not_found`. Report what was actually observed.
- [ ] **Step 5: Checkpoint:** `git status` lists only intended changes; nothing committed.
