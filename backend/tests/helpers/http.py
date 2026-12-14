"""Test-only HTTP helpers."""

import uuid
from dataclasses import dataclass

from httpx import AsyncClient

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.security import hash_password
from tests.helpers.db import insert_user
from tests.helpers.factories import make_password_credential


@dataclass(frozen=True)
class AuthedUser:
    id: uuid.UUID
    headers: dict[str, str]


async def create_account(
    email: str | None = None, password: str = "s3cretpass", full_name: str = "Al"
) -> tuple[uuid.UUID, str]:
    """Commit a user of the test workspace who can sign in with `password`; return their id and
    email. Unlike `auth.register`, it opens no workspace and adds no sample teams, so tests start
    from empty tables."""
    email = email or f"{uuid.uuid4().hex}@example.com"
    async with get_sessionmaker()() as session:
        user = await insert_user(session, email, full_name=full_name)
        session.add(make_password_credential(user, password_hash=hash_password(password)))
        await commit_session(session)
    return user.id, email


async def register_and_login(client: AsyncClient) -> AuthedUser:
    """Create a fresh account, sign in through the API and return their id and bearer header."""
    user_id, email = await create_account()
    r = await client.post("/api/auth.login", json={"email": email, "password": "s3cretpass"})
    assert r.status_code == 200
    return AuthedUser(user_id, {"Authorization": f"Bearer {r.json()['access_token']}"})
