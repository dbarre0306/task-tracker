import hashlib
import secrets
import uuid
from datetime import datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.shared.domain.errors import AuthError

_hasher = PasswordHasher()
_ALGORITHM = "HS256"


def hash_password(plain: str) -> str:
    return _hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, plain)
    except (VerificationError, InvalidHashError):
        return False


# Valid argon2 hash used to equalize timing when the user does not exist.
DUMMY_HASH = _hasher.hash("dummy-password-for-timing-equalization")


def create_access_token(user_id: uuid.UUID, now: datetime, secret: str, ttl: timedelta) -> str:
    # Registered JWT claims (RFC 7519): sub = subject (who the token is about, here the
    # user id as a string), iat = issued-at time, exp = expiration time after which the
    # token must be rejected.
    claims = {"sub": str(user_id), "iat": now, "exp": now + ttl}
    return jwt.encode(claims, secret, algorithm=_ALGORITHM)


def decode_access_token(token: str, now: datetime, secret: str) -> uuid.UUID:
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=[_ALGORITHM],
            options={"require": ["sub", "exp", "iat"], "verify_exp": False, "verify_iat": False},
        )
        exp = claims["exp"]
        if exp <= now.timestamp():
            raise AuthError("token_expired", "Access token has expired.")
        return uuid.UUID(claims["sub"])
    except AuthError:
        raise
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise AuthError("invalid_auth") from exc


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
