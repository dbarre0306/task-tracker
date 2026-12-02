# S6 story 1: full task data in the task table (design)

Source: `tmp/s6-tasks.md`, story 1. Size: small change.

## Intent and why

The task table shows only Key and Title, so a member has to open each task to see anything else.
Every member (owner, contributor, viewer) should see key, title, description, assignee name,
priority, status and due date in the table itself.

## Goals

- Table columns: key, title, description, assignee name, priority, status, due date.
- Long descriptions wrap onto more lines (no truncation to one line).
- Works for viewers, who cannot call `orgs.listMembers` (it needs `ORG_MANAGE`).

## Non-goals

- Sorting, filtering, URL state, deleted-task toggle (stories 2-4).
- Resolving the stale-assignee problem (`tmp/todo/stale-task-assignees.md`). We only decide how
  such a task is displayed.
- Changing the detail sheet.

## Anti-goals

- Leaking member emails to viewers. Only the display name goes out.
- A second request per row or per page just to get names.

## Approaches

1. **Name in the list response (chosen).** `tasks.list` resolves assignee names in one batch via
   the existing `users` `get_users` local endpoint and returns `assignee_name`. No extra request,
   no change to who may see the member list, and it works for former members.
2. Open `orgs.listMembers` to all members and join in the browser. Exposes emails to viewers and
   cannot name a removed member.
3. A separate name-only endpoint. More surface for no gain.

## Decisions

- **Real name for former members** (your call): the name comes from the user record, not the
  membership, so a downgraded or removed assignee still shows their name. Users can open the task
  for details.
- No assignee shows an empty cell rendered as "Unassigned" (my call, muted text).
- `assignee_name` is on the **list** item only (a `TaskListItemOut` extending `TaskOut`), so
  `create`/`get`/`getByKey` responses stay unchanged (my call; revisit if the sheet needs it).
- Handler: `list_tasks` calls `uow.get_users(ids)` through `ListTasksUnitOfWork` (wrapping the
  local endpoint, per CLAUDE.md), one call per page with the distinct assignee ids; an id that
  does not resolve gives `assignee_name = None`.
- Frontend: `TaskRows` renders the extra cells; `pnpm api:generate`/`make api-types` regenerates
  `generated.ts` (never hand-edited). Priority and status show as readable labels, due date as a
  locale date, empty due date as an em dash (my calls).

## Left to the builder

Column widths and responsive behavior, label wording, test layout (handler tests with a fake
`get_users`; one DB test; a `TasksPage` test per column and for the wrapped description).
