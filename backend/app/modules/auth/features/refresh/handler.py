from dataclasses import dataclass
from datetime import datetime, timedelta

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.refresh.unit_of_work import RefreshUnitOfWork
from app.modules.users.features.get_user.local_endpoint import get_user
from app.shared.domain.errors import AuthError
from app.shared.security import create_access_token, hash_refresh_token, new_refresh_token


@dataclass(frozen=True)
class AuthTimings:
    jwt_secret: str
    access_ttl: timedelta
    refresh_ttl: timedelta


@dataclass(frozen=True)
class Refresh:
    raw_token: str | None


@dataclass(frozen=True)
class RefreshResult:
    access_token: str
    refresh_token: str


class TokenAlreadyUsed(AuthError):
    """Used or revoked token (lost a race / replay). The cookie must NOT be cleared: it may
    already hold the winner's rotated token. Still reported as `invalid_auth`."""


def _invalid() -> AuthError:
    return AuthError("invalid_auth", "Invalid or expired session.")


async def handle(
    cmd: Refresh, uow: RefreshUnitOfWork, now: datetime, timings: AuthTimings
) -> RefreshResult:
    if not cmd.raw_token:
        raise _invalid()
    # Row lock: a concurrent refresh with the same token waits here, then sees used_at set.
    tokens = uow.refresh_tokens
    token = await tokens.get_by_hash_for_update(hash_refresh_token(cmd.raw_token))
    if token is None:
        raise _invalid()
    if token.used_at is not None or token.revoked_at is not None:
        raise TokenAlreadyUsed("invalid_auth", "Invalid or expired session.")
    if not token.is_usable(now):
        raise _invalid()
    user = await get_user(uow, token.user_id)
    if user is None or not user.is_active:
        raise _invalid()

    token.used_at = now
    raw = new_refresh_token()
    tokens.add(
        RefreshToken(
            user_id=user.id,
            family_id=token.family_id,
            token_hash=hash_refresh_token(raw),
            expires_at=token.expires_at,  # absolute session lifetime
        )
    )
    access = create_access_token(user.id, now, timings.jwt_secret, timings.access_ttl)
    return RefreshResult(access_token=access, refresh_token=raw)
