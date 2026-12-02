# S6 Story 1: Full Task Data in the Task Table Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every org member sees key, title, description, assignee name, priority, status and due
date in the task table.

**Architecture:** `tasks.list` resolves assignee names in one batch through the existing `users`
`get_users` local endpoint (wrapped by `ListTasksUnitOfWork`) and returns `assignee_name` on each
list item. The frontend regenerates its API types and renders the extra columns.

**Tech Stack:** FastAPI, SQLAlchemy 2.0 async, pytest (backend, uv); React, RTK Query, Vitest,
RTL, MSW (frontend, pnpm).

**Spec:** `docs/superpowers/specs/2026-12-01-s6-story1-task-table-design.md`

## Global Constraints

- Lines and comments at most 100 columns; run `uv run ruff format` / `pnpm format`, don't wrap by
  hand.
- **Do not commit or open a PR** (CLAUDE.md); leave all changes in the working tree.
- Handlers are framework-free and persistence-free; cross-module calls go through the slice's
  `unit_of_work.py` wrapping a `local_endpoint`, never imported by the handler.
- `GET` methods carry no body; `tasks.list` stays a `GET`. Never hand-edit
  `frontend/src/api/generated.ts`; regenerate it with `make api-types`.
- Only the display name leaves the backend, never member emails. `assignee_name` is on list items
  only; `tasks.create`, `tasks.get` and `tasks.getByKey` responses stay unchanged.
- Former members keep showing their real name (the name comes from the user record).
- No assignee renders as muted "Unassigned"; no due date as "—".

## Review Focus

- Assignee id that no longer resolves to a user: `assignee_name` is `null`, the list still
  succeeds (Task 1).
- Many tasks sharing one assignee: one batch call with distinct ids, not one per task (Task 1).
- No assigned tasks on the page: no `get_users` call at all (Task 1).
- A viewer lists a page with assigned tasks and gets names, not emails (Task 1, endpoint test).
- Very long or multi-line description wraps and does not break the row layout (Task 2).

---

## File Structure

- Modify `backend/app/modules/tasks/features/list_tasks/schemas.py`: add `TaskListItemOut`.
- Modify `backend/app/modules/tasks/features/list_tasks/unit_of_work.py`: add `get_users` wrapper.
- Modify `backend/app/modules/tasks/features/list_tasks/handler.py`: return a `TaskPage`.
- Modify `backend/app/modules/tasks/features/list_tasks/rpc_endpoint.py`: build the items.
- Modify the slice's `tests/test_handler.py` and `tests/test_endpoint.py`.
- Regenerate `backend/openapi.json` and `frontend/src/api/generated.ts` (`make api-types`).
- Modify `frontend/src/features/tasks/schemas.ts` (status/priority labels),
  `TasksPage.tsx` (columns) and `TasksPage.test.tsx`.

### Task 1: Backend returns `assignee_name` on list items

**Files:**
- Modify: `backend/app/modules/tasks/features/list_tasks/{schemas,unit_of_work,handler,rpc_endpoint}.py`
- Test: `backend/app/modules/tasks/features/list_tasks/tests/test_handler.py`, `test_endpoint.py`

**Interfaces:**
- Consumes: `app.modules.users.features.get_users.local_endpoint.get_users(uow, user_ids) ->
  list[UserDTO]` (unknown ids are skipped; `UserDTO.id`, `UserDTO.full_name`).
- Produces:
  - `ListTasksUnitOfWork.get_users(self, user_ids: list[uuid.UUID]) -> list[UserDTO]`
  - `@dataclass(frozen=True) class TaskPage: tasks: list[Task]; assignee_names:
    dict[uuid.UUID, str]; next_cursor: str` in `handler.py`; `handle(...) -> TaskPage`
  - `class TaskListItemOut(TaskOut): assignee_name: str | None` in `schemas.py`;
    `TasksListResponse.tasks: list[TaskListItemOut]`

- [ ] **Step 1: Update and add handler tests** in `test_handler.py`. Existing tests unpack
  `tasks, _ = ...` / `_, next_cursor = ...`; change them to read `page.tasks` and
  `page.next_cursor`. Add a `FakeUsers` async callable recording the ids it was asked for and
  returning `UserDTO`s for known ids, passed as `fake_uow(..., get_users=fake)`. New tests:
  - `test_names_each_assignee_from_the_users_module`: two tasks assigned to different users →
    `page.assignee_names == {ada.id: "Ada Lovelace", vic.id: "Vic"}`.
  - `test_asks_for_each_distinct_assignee_once`: three tasks, two sharing an assignee →
    the fake was called once with exactly two distinct ids.
  - `test_an_assignee_without_a_user_has_no_name`: fake returns nothing → `assignee_names == {}`
    and the handler does not raise.
  - `test_unassigned_tasks_do_not_look_anyone_up`: no assignees → fake never called.
  Give `_task` an optional `assignee_id` argument.

- [ ] **Step 2: Run** `cd backend && uv run pytest app/modules/tasks/features/list_tasks/tests/test_handler.py -v`
  Expected: FAIL (`TaskPage` / `get_users` missing).

- [ ] **Step 3: Implement** `ListTasksUnitOfWork.get_users` (same shape as
  `ListMembersUnitOfWork.get_users`) and `TaskPage` + `handle` in `handler.py`: after
  authorization and listing, collect distinct non-null `assignee_id`s; if none, skip the lookup;
  otherwise one `uow.get_users(ids)` call and map `id -> full_name`. Give the "distinct assignee
  ids" step its own small named function per CLAUDE.md (e.g. `assignee_ids(tasks)`).

- [ ] **Step 4: Run** the handler tests again. Expected: PASS.

- [ ] **Step 5: Write the failing endpoint test** in `test_endpoint.py` (DB marker, existing
  helpers): `test_list_includes_the_assignee_name_for_a_viewer_and_no_email`: owner creates a
  task assigned to a contributor (`tasks.create` with `assignee_id`), a viewer lists, and the
  item has `assignee_name == <contributor's full name>`, an unassigned task has
  `assignee_name is None`, and the item contains no `email` key. Run it; expected FAIL.

- [ ] **Step 6: Implement** `TaskListItemOut` and wire `tasks_list` in `rpc_endpoint.py`: build
  each item from the task via `TaskOut` fields plus
  `assignee_name=page.assignee_names.get(t.assignee_id)` (None when unassigned or unresolved).

- [ ] **Step 7: Verify** `cd backend && uv run pytest -m "not db" app/modules/tasks` and
  (Postgres up: `docker compose up -d db`) `uv run pytest app/modules/tasks`, then
  `uv run ruff check && uv run ruff format --check && uv run mypy app tests && uv run lint-imports`.
  Expected: all pass.

### Task 2: Regenerate API types and render the full table

**Files:**
- Modify: `frontend/src/features/tasks/schemas.ts`, `frontend/src/features/tasks/TasksPage.tsx`
- Test: `frontend/src/features/tasks/TasksPage.test.tsx`
- Regenerated: `backend/openapi.json`, `frontend/src/api/generated.ts`

**Interfaces:**
- Consumes: `TaskListItemOut` (with `assignee_name: string | null`) from `@/api/generated`,
  produced by `make api-types` after Task 1.
- Produces: `STATUSES: { value: TaskStatus; label: string }[]` exported from `schemas.ts`
  (To do, In progress, Done, Cancelled), next to the existing `PRIORITIES`.

- [ ] **Step 1: Run `make api-types`.** Expected: `generated.ts` now declares
  `TaskListItemOut` and `tasksList` returns it; no hand edits.

- [ ] **Step 2: Update/add tests** in `TasksPage.test.tsx`. Give the `task()` fixture an
  `assignee_name: null` default. Change the header assertion to
  `['Key', 'Title', 'Description', 'Assignee', 'Priority', 'Status', 'Due date', 'Actions']`.
  New tests:
  - `shows description, assignee name, priority, status and due date for each task`: a task with
    `description: 'Fix the login'`, `assignee_name: 'Ada Lovelace'`, `priority: 'high'`,
    `status: 'in_progress'`, `due_date: '2026-12-24'` → the row contains "Fix the login",
    "Ada Lovelace", "High", "In progress" and the date formatted by
    `new Date('2026-12-24T00:00:00').toLocaleDateString()` (avoid timezone shift).
  - `shows Unassigned and a dash for a task with no assignee or due date`.
  - `shows a former member by name`: `assignee_id` set, `assignee_name: 'Vic'` → "Vic" shown.
  - `a viewer sees the same columns without the Actions column` (`base('viewer')`).
  - `keeps a multi-line description whole`: description `'line one\nline two'` → cell text
    content equals it (wrapping is CSS: `whitespace-pre-wrap`).

- [ ] **Step 3: Run** `cd frontend && pnpm vitest run src/features/tasks/TasksPage.test.tsx`.
  Expected: new/changed tests FAIL.

- [ ] **Step 4: Implement** in `TasksPage.tsx`: add the five header cells and row cells (Actions
  stays last and conditional on `canWrite`); update the `columns` count used by the "Load more"
  and error rows to `7` plus one when `onDelete` is set. Description cell uses
  `whitespace-pre-wrap break-words` and a bounded width (`max-w-md`) so long text wraps; assignee
  cell shows muted "Unassigned" when `assignee_name` is null and `assignee_id` is null (if
  `assignee_id` is set but the name is null, show "Unknown user"); priority and status use the
  `PRIORITIES` / `STATUSES` labels; due date is `toLocaleDateString()` of the date at local
  midnight, "—" when null. Use `useTasksListQuery`'s typed items as-is (`TaskListItemOut` is
  assignable to `TaskOut` for `onDelete`).

- [ ] **Step 5: Verify** `cd frontend && pnpm vitest run src/features/tasks && pnpm lint &&
  pnpm typecheck && pnpm format --check` (or `pnpm format` then re-run lint). Expected: pass.

- [ ] **Step 6: Final check** from the repo root: `make backend-test` and `make frontend-test`
  both pass; `git status` shows only the files listed above, uncommitted.

## Self-Review Notes

- Spec coverage: columns and wrapping (Task 2), name via batch lookup incl. former members and
  unresolved (Task 1), viewers and no emails (Task 1 endpoint test), list-only field (Task 1),
  Unassigned/dash/labels (Task 2). Non-goals (sorting, filtering, sheet) are untouched.
- Deviation from the skill template: no commit steps, because CLAUDE.md forbids committing
  unless asked. The unresolved-assignee label "Unknown user" is a plan-level call not in the spec.
