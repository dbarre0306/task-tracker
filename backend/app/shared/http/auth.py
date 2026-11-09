from datetime import datetime

from fastapi import Depends, Request

from app.config import get_settings
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.domain.errors import AuthError
from app.shared.security import decode_access_token


async def current_actor(request: Request, at: datetime = Depends(now)) -> Actor:
    """Resolve the caller from `Authorization: Bearer <jwt>`; raises AuthError (401) otherwise."""
    header = request.headers.get("authorization")
    if header is None:
        raise AuthError("not_authed", "Authentication required.")
    scheme, _, token = header.partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        raise AuthError("invalid_auth")
    user_id = decode_access_token(token, at, get_settings().jwt_secret)
    return Actor(user_id=user_id)
