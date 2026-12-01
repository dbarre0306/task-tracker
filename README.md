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

`up`, `down`, `backend-test`, `frontend-test`, `lint`, `migrate`, `api-types`, `seed`.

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
- **Login rate limit** (5 login requests per minute per client IP) is in-memory and per process, so it is not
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

- **Methods.** `orgs.listMembers` (a `GET`), `orgs.addMember` (by email, for someone who already has
  an account, with the role to give), `orgs.changeMemberRole` and `orgs.removeMember`.
- **Owners only.** Contributors and viewers get `permission_denied` from all four.
- **Clear errors.** Adding an unknown email fails with `user_not_found`, and adding someone who is
  already a member with `already_member`. Demoting or removing the only owner fails with
  `last_owner`, so an organization always keeps at least one owner.
- **Audit trail.** Each change records who did what to whom (`org.member_added`,
  `org.member_role_changed`, `org.member_removed`), including the role before and after for a role
  change.
- **Members page.** Owners get a Members button on the organization page, which opens
  `/orgs/<slug>/members`: a table of name, email and role, with a form to add a person, a role
  dropdown on each row and a Remove button that asks for confirmation. Controls for the only owner
  are disabled with an explanation. Contributors and viewers see no button, and visiting the URL shows
  them that the page is not available.

## Layout

- `backend/` — uv-managed Python project. Modules under `app/modules/` (`users`, `auth`, `registration`, `orgs`, `audit`, `webhooks`,
  `health`),
  each with `domain/`, `features/` (one folder per use case) and `persistence/`; shared persistence plumbing in `app/persistence/`.
- `frontend/` — Vite app; API client generated from the backend OpenAPI schema (`make api-types`).
