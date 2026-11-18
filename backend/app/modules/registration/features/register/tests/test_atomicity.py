import uuid

import pytest
from httpx import AsyncClient

from app.bootstrap import start_mappers
from app.modules.users.api.dependencies import SqlUsersApi
from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.db import insert_user
from tests.helpers.factories import make_password_credential

pytestmark = pytest.mark.db


async def test_register_conflict_on_credential_email_rolls_back_user(
    db_client: AsyncClient,
) -> None:
    start_mappers()
    taken = f"{uuid.uuid4().hex}@example.test"
    async with get_sessionmaker()() as session:
        holder = await insert_user(session)  # a different user's email, same credential email
        session.add(make_password_credential(holder, email=taken))
        await commit_session(session)

    r = await db_client.post(
        "/api/auth.register",
        json={"email": taken, "password": "s3cretpass", "full_name": "Newcomer"},
    )

    assert r.status_code == 409
    assert r.json()["error"] == "email_taken"
    async with get_sessionmaker()() as session:
        assert await SqlUsersApi(session).get_by_email(taken) is None


async def test_register_then_login_round_trip(db_client: AsyncClient) -> None:
    email = f"{uuid.uuid4().hex}@example.test"
    body = {"email": email, "password": "s3cretpass", "full_name": "Alice"}

    assert (await db_client.post("/api/auth.register", json=body)).status_code == 200
    login = await db_client.post("/api/auth.login", json={"email": email, "password": "s3cretpass"})

    assert login.status_code == 200
    assert login.json()["user"]["email"] == email
