import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.login.unit_of_work import LoginUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user
from app.shared.domain.errors import AuthError
from app.shared.domain.values import Email
from app.shared.security import (
    DUMMY_HASH,
    create_access_token,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)


@dataclass(frozen=True)
class AuthTimings:
    jwt_secret: str
    access_ttl: timedelta
    refresh_ttl: timedelta


@dataclass(frozen=True)
class Login:
    email: str
    password: str


@dataclass(frozen=True)
class LoginResult:
    user: UserDTO
    access_token: str
    refresh_token: str


def _invalid() -> AuthError:
    return AuthError("invalid_credentials", "Invalid email or password.")


async def handle(
    cmd: Login, uow: LoginUnitOfWork, now: datetime, settings_values: AuthTimings
) -> LoginResult:
    email = Email.parse(cmd.email)
    credential = await uow.credentials.get_by_email(email.value)
    if credential is None:
        # Result is discarded: hashing is slow, so skipping it for unknown emails
        # would let timing reveal which emails are registered (user enumeration).
        # An attacker can time the responses and tell which emails have accounts,
        # even though both cases return the same invalid_credentials error.
        verify_password(cmd.password, DUMMY_HASH)
        raise _invalid()
    if not verify_password(cmd.password, credential.password_hash):
        raise _invalid()
    user = await get_user(uow, credential.user_id)
    if user is None or not user.is_active:
        raise _invalid()

    raw = new_refresh_token()
    uow.refresh_tokens.add(
        RefreshToken(
            user_id=user.id,
            family_id=str(uuid.uuid4()),
            token_hash=hash_refresh_token(raw),
            expires_at=now + settings_values.refresh_ttl,
        )
    )
    access = create_access_token(
        user.id, now, settings_values.jwt_secret, settings_values.access_ttl
    )
    return LoginResult(user=user, access_token=access, refresh_token=raw)
