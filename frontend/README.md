# Task Tracker frontend

React 19 + TypeScript (strict), built with Vite and managed with **pnpm**. UI from shadcn/ui
(`base-nova` style, on Base UI) with Tailwind CSS; server state in RTK Query, generated from the
backend's OpenAPI schema.

## Quick start

The backend must be running on `http://localhost:8000` (see `../backend/README.md`), or run the
whole stack with `make up` from the repo root.

```sh
pnpm install
pnpm dev            # http://localhost:5173
```

| Task                                   | Command                                                                             |
| -------------------------------------- | ----------------------------------------------------------------------------------- |
| Tests (Vitest + Testing Library + MSW) | `pnpm test` · one file: `pnpm vitest run src/features/home/HomePage.test.tsx`       |
| Lint, types, format                    | `pnpm lint` · `pnpm typecheck` · `pnpm format`                                      |
| Production build                       | `pnpm build`                                                                        |
| Regenerate the API client              | `make api-types` (repo root), or `pnpm api:generate` after exporting `openapi.json` |

Vite proxies `/api`, `/healthz` and `/readyz` to `API_PROXY_TARGET` (default
`http://localhost:8000`), so the app and the API share one origin and the refresh cookie just
works. pnpm blocks dependency build scripts; approvals are in `pnpm-workspace.yaml`
(`allowBuilds`).

## Architecture

```
src/
  app/          router.tsx (routes), store.ts (Redux store)
  api/          baseApi.ts, generated.ts (never hand-edit), enhanced.ts (tags, optimistic updates)
  auth/         session slice, silent refresh on load, RequireAuth, useLogout, useWorkspace
  components/   shared pieces (DataTable, TagChip, SearchBox, ErrorNote, ...) and ui/ (shadcn)
    layout/     AppShell, Sidebar, Breadcrumbs, PageHeader, UserMenu
  features/     one folder per screen or capability
  ui/           uiSlice.ts (client-only preferences)
```

Organized by feature, not file type: `dashboard`, `board` (dnd-kit kanban), `tasks` (list, task
sheet, edit form, version-conflict dialog, tag picker), `projects`, `tags`, `comments`,
`members`, `people`, `teams`, `webhooks`, `audit`, `help`, `login`, `register`, `home`.

### Talking to the API

The backend is a Slack-style RPC API (`/api/<family>.<method>`, `GET` reads and `POST` writes;
see the backend README's RPC conventions). The client is never written by hand:

1. `make api-types` exports `backend/openapi.json` and runs `@rtk-query/codegen-openapi`
   (`openapi-config.ts`), producing `src/api/generated.ts`: one endpoint per method, named from
   its `operationId` (`tasks.create` -> `tasksCreate` -> `useTasksCreateMutation`). `GET` methods
   become queries, `POST` methods mutations. CI fails if the committed file drifts.
2. `src/api/enhanced.ts` adds cache tags (so a write refetches the reads it affects) and
   hand-written cache updates: `tasksMove` patches the board optimistically and rolls back on an
   error, and the audit log's "Load more" pages merge into one cache entry.
3. `baseQueryWithReauth.ts` sends the in-memory access token, and on a 401 (`token_expired`,
   `invalid_auth`) calls `auth.refresh` once (behind a mutex, so parallel requests share it) and retries. A `GET` list
   argument goes out as a repeated key (`tags=a&tags=b`) through `toQueryString`.

Errors come back as `{ ok: false, error, message, details }`. Components branch on the stable
`error` code (`task_version_conflict` opens the conflict dialog, `wip_limit_exceeded` links to
the help page) and show the rest with `errorToast(title, why)` or an inline `ErrorNote`; errors
stay until dismissed.

### State

- **Server state** lives only in RTK Query; it is never copied into Redux slices.
- **Client state** is in small slices: the session (`auth`: access token in memory, never in
  storage) and UI preferences (`ui`: the list or board view last used per project).
- **The address is state too.** Filters, search, the selected team and the open task live in the
  URL, so a link or a reload shows the same view.

### UI conventions

- **Sheet or dialog.** Something you open to read and stay in gets a side `Sheet` with its own
  address (a task, over the list, board or dashboard). A quick edit, a create form or a
  confirmation is a `Dialog` with no address.
- **Every dialog** has a visible Cancel button (first in the footer) besides the close icon and
  Escape.
- **Forms** use React Hook Form with zod schemas that restate the server's limits, so most
  mistakes are caught before sending.
- **Theme.** Tokens in `src/index.css`: paper and ink, a slate sidebar, one marigold `signal` for
  "you are here" and focus; headings in Bricolage Grotesque. Light and dark modes.
- shadcn components are added with `pnpm dlx shadcn@latest add <name>`. They use Base UI, so
  triggers take a `render` prop (`<Button render={<Link … />}>`), not `asChild`.

## Testing

Vitest with jsdom, Testing Library and MSW 3 for the network (`onUnhandledFrame`). Tests render
whole features against mocked API responses and assert what a user sees and can do; `baseApi`
uses an absolute `window.location.origin` base URL so `fetch` works under jsdom.
