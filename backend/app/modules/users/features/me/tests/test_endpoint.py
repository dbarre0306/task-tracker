import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.config import get_settings
from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.session import commit_session, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork
from app.shared.security import create_access_token
from tests.helpers.factories import make_user

pytestmark = pytest.mark.db


def _bearer(user_id: uuid.UUID) -> dict[str, str]:
    token = create_access_token(
        user_id, datetime.now(UTC), get_settings().jwt_secret, timedelta(minutes=5)
    )
    return {"Authorization": f"Bearer {token}"}


async def test_me_returns_user_and_empty_memberships(db_client: AsyncClient) -> None:
    email = f"{uuid.uuid4().hex}@example.com"
    r = await db_client.post(
        "/api/auth.register", json={"email": email, "password": "s3cretpass", "full_name": "Al"}
    )
    uid = r.json()["user"]["id"]
    r = await db_client.get("/api/users.me", headers=_bearer(uid))
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["user"] == {"id": uid, "email": email, "full_name": "Al"}
    assert body["memberships"] == []


async def test_me_without_bearer_401(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/users.me")
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_me_unknown_user_401(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/users.me", headers=_bearer(uuid.uuid4()))
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_auth"


async def test_me_inactive_user_401(db_client: AsyncClient) -> None:
    async with get_sessionmaker()() as session:
        uow = UnitOfWork(session)
        user = make_user(is_active=False)
        uow.repo(SqlUserRepository).add(user)
        await commit_session(session)
        uid = user.id
    r = await db_client.get("/api/users.me", headers=_bearer(uid))
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_auth"
