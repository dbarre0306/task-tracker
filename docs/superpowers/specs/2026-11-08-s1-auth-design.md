# S1 — Register, log in, and stay logged in: design

Source: story S1 in `task-tracker-spec.md`. The master spec's architecture rules (RPC envelope, vertical slices, hexagonal DB access, import-linter contracts) apply unchanged; this document records only what S1 needs and the decisions made for it.

## Intent

A visitor can create an account and log in. A logged-in user stays logged in across page reloads until they log out. Access tokens live only in memory on the client; the refresh token lives in an HttpOnly cookie and is **revocable server-side**.

## Goals

- Five RPC methods: `auth.register`, `auth.login`, `auth.refresh`, `auth.logout`, `auth.me`.
- Server-side refresh-token revocation (on logout) and rotation. No reuse detection: this is a demo app.
- Frontend login/register pages, in-memory access token, transparent refresh, route protection, logout.
- Meets the S1 acceptance criteria in the master spec (email-taken field error, survive reload, transparent refresh on expiry, logout sticks, sixth failed login in a minute → 429 `ratelimited`).

## Non-goals

- Organizations, memberships, roles (S2+). `auth.me` returns `memberships: []` until S2 adds the table.
- Email verification, password reset, change password, OAuth.
- "Log out everywhere" UI (the data model supports it; no method in S1).
- Audit entries and webhook events: `register` is not org-scoped, and the audit table does not exist until S2. Nothing is retrofitted later beyond adding audit to register in S2 if desired (builder's call then).

## Anti-goals

- Access or refresh tokens in `localStorage`/`sessionStorage`.
- Plaintext refresh tokens in the database.
- Login responses that reveal whether an email exists.

## Decisions made by the user

- **Refresh revocation is server-side**: a `refresh_tokens` table; logout revokes; rotation marks the old token used.
- **No reuse-triggered revocation**: presenting an already-used token returns a plain 401; other tokens in the family are left to expire naturally (demo app).

## Backend design

**Tables (one migration, `0002`):**

- `users`: per master spec (`email` unique lowercased, `password_hash`, `full_name`, `is_active`, timestamps).
- `refresh_tokens`: `id`, `user_id`, `family_id` (UUID, shared by all tokens descended from one login), `token_hash` (SHA-256 of the opaque token, unique), `expires_at`, `used_at` (nullable), `revoked_at` (nullable), timestamps.

**Refresh token format:** opaque random string (≥32 bytes, urlsafe), not a JWT, stored hashed. Access token is a JWT (`pyjwt`) carrying user id and expiry (`jwt_access_ttl_minutes`).

**Repositories:** `SqlUserRepository` (`get`, `get_by_email`, `add`); `SqlRefreshTokenRepository` (`add`, `get_by_hash` taking a row lock, `revoke_family`). Locking is `with_for_update` inside the repository method, per the master spec.

**Slices** (each with `endpoint.py`, `schemas.py`, `handler.py`, `ports.py`, `tests/`; none have `events.py`):

- `register`: creates user (argon2 hash). Duplicate email → 409 `email_taken` (via the constraint-name translation in `persistence/errors.py`). Returns `user`. Does not log the user in.
- `login`: verifies password; unknown email and wrong password both → 401 `invalid_credentials`, with a dummy hash verify on unknown email to keep timing similar. Inactive user → same error. Returns `access_token` and `user`; sets refresh cookie (new family). Rate limited 5/minute per IP.
- `refresh`: reads cookie, looks up by hash with row lock. Valid (not expired, not used, not revoked) → mark used, issue a new token in the same family, rotate cookie, return new `access_token`. If the token is **already used or revoked**, return 401 `invalid_auth` without touching any other token. Missing/unknown/expired → 401 `invalid_auth` and clear the cookie.
- `logout`: if the cookie matches a token, revoke its whole family; always clear the cookie and return `ok: true` (idempotent, no auth required).
- `me`: returns `user` and `memberships` (empty list in S1). Requires bearer token.

**Shared kernel additions:** `shared/security.py` (argon2 hash/verify, JWT encode/decode, refresh-token generate/hash); `shared/http/auth.py` `current_actor` dependency (JWT → `Actor`; `not_authed` when missing, `token_expired` / `invalid_auth` otherwise); `User` entity and `Email` value object in `shared/domain`; imperative mapping and table in `persistence`. `Actor` dataclass holds `user_id`.

**Cookie:** name `refresh_token`, `HttpOnly`, `SameSite=Strict`, `Path=/api`, `Secure` when not in development, max-age = refresh TTL.

**Rate limiting:** slowapi on `login` only, keyed by client IP, in-memory storage (single-process; noted in the README as a known limit). Exceeding returns 429 `ratelimited` with `Retry-After`.

**Tests:** handler tests with in-memory port fakes; endpoint tests via `db_client`; repository tests for the new repositories; a DB-backed test that two concurrent `refresh` calls with the same token result in exactly one success and one 401, and that the winner's new token still works; an endpoint test that the sixth bad login in a minute returns 429. Add each port to `tests/test_ports_satisfied.py`. Run `make api-types` and commit the regenerated `generated.ts` (read method `auth.me` added to the query override regex if its suffix is not already covered).

## Frontend design

- `auth` Redux slice: `accessToken`, `user`, `status` (`unknown | authenticated | anonymous`). Token in memory only.
- `baseQueryWithReauth`: on 401 `token_expired`/`invalid_auth`, a mutex ensures a single `auth.refresh` call; on success retry the original request, on failure clear auth state.
- Bootstrap: on app load, call `auth.refresh` silently; show a loading state until `status` resolves.
- Pages (React Hook Form + zod, shadcn components): `/login`, `/register`. Server `email_taken` is mapped onto the email field ("email already registered"); `invalid_credentials` shows a form-level error; `ratelimited` shows a rate-limit message. Successful register redirects to login.
- `RequireAuth` route guard redirects anonymous users to `/login`, preserving the intended location.
- User menu in `AppShell` with logout: calls `auth.logout`, clears state, navigates to `/login`.
- Tests: Vitest + RTL + MSW for register error mapping, login success, reauth-on-expiry retry, and logout redirect.

## Constraints

Master-spec rules and `CLAUDE.md` apply: uv only, no SQLite, `rpc_method` registration only, router added to `app/routers.py`, handlers framework-free, `make api-types` after endpoint/schema changes, never hand-edit `generated.ts`, no commits or PRs unless the user asks.

## Left to the builder

Password policy (suggested: min 8 chars), argon2 parameters, exact JWT claims, zod schema details, form layout, loading/skeleton visuals, cleanup of expired `refresh_tokens` rows (not required for S1).

## My calls (please check)

1. Reuse of a rotated token returns 401 only; nothing else is revoked (per user). `family_id` is kept in the schema so logout can revoke all tokens from one login.
2. Refresh tokens are opaque and hashed (SHA-256), not JWTs.
3. No audit entries or webhook events in S1; the audit table arrives in S2.
4. Register does not auto-login; the user is redirected to the login page.
5. Rate limiting is in-memory per process (fine for single-instance dev/demo).
6. `logout` needs no bearer token and is idempotent.
7. `auth.me` returns `memberships: []` until S2.
8. Session lifetime is **absolute**: every token in a family carries the family's original `expires_at` (login time + `jwt_refresh_ttl_days`), so rotation never extends a session past 7 days.
9. Client IP for the login limit: a `trust_forwarded_for` setting (default off). When on, the limiter uses the first `X-Forwarded-For` entry; the Vite proxy and nginx configs set the header. Off by default so the header can't be spoofed on a directly exposed API.
10. `refresh` re-checks `is_active` and rejects inactive users (401 `invalid_auth`). `current_actor` does not hit the DB, so a deactivated user's access token works until it expires (max 15 minutes).
11. Bootstrap calls `auth.refresh` and then `auth.me` to fill the `user` in the `auth` slice; `refresh` returns only `access_token`.
12. Two tabs refreshing at once: the loser gets a 401 and lands on the login page, but the winner's token stays valid, so a reload recovers the session. The frontend also single-flights bootstrap within a tab (covers StrictMode's double effect).
