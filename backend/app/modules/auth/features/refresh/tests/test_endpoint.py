import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.persistence.session import commit_session, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork
from app.shared.security import hash_refresh_token, new_refresh_token
from tests.helpers.factories import make_refresh_token, make_user

pytestmark = pytest.mark.db


async def _login(c: AsyncClient) -> str:
    email = f"{uuid.uuid4().hex}@example.com"
    r = await c.post(
        "/api/auth.register", json={"email": email, "password": "s3cretpass", "full_name": "Al"}
    )
    assert r.status_code == 200
    r = await c.post("/api/auth.login", json={"email": email, "password": "s3cretpass"})
    assert r.status_code == 200
    token = r.cookies["refresh_token"]
    c.cookies.clear()
    return token


def _cookie(raw: str) -> dict[str, str]:
    return {"Cookie": f"refresh_token={raw}"}


def _is_clearing(set_cookie: str) -> bool:
    return set_cookie.startswith("refresh_token=") and "Max-Age=0" in set_cookie


async def test_missing_cookie_401_and_clears(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/auth.refresh", json={})
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_auth"
    assert _is_clearing(r.headers["set-cookie"])


async def test_garbage_cookie_401_and_clears(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/auth.refresh", json={}, headers=_cookie("garbage"))
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_auth"
    assert _is_clearing(r.headers["set-cookie"])


async def test_valid_cookie_rotates(db_client: AsyncClient) -> None:
    old = await _login(db_client)
    r = await db_client.post("/api/auth.refresh", json={}, headers=_cookie(old))
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert r.json()["access_token"]
    new = r.cookies["refresh_token"]
    assert new
    assert new != old
    cookie = r.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "Path=/api" in cookie
    assert "SameSite=strict" in cookie
    db_client.cookies.clear()

    r2 = await db_client.post("/api/auth.refresh", json={}, headers=_cookie(old))
    assert r2.status_code == 401
    assert r2.json()["error"] == "invalid_auth"
    assert "set-cookie" not in r2.headers


async def test_expired_token_401_and_clears(db_client: AsyncClient) -> None:
    raw = new_refresh_token()
    async with get_sessionmaker()() as session:
        uow = UnitOfWork(session)
        user = make_user()
        session.add(user)
        await commit_session(session)
        uow.repo(SqlRefreshTokenRepository).add(
            make_refresh_token(
                user.id,
                token_hash=hash_refresh_token(raw),
                expires_at=datetime.now(UTC) - timedelta(minutes=1),
            )
        )
        await commit_session(session)
    r = await db_client.post("/api/auth.refresh", json={}, headers=_cookie(raw))
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_auth"
    assert _is_clearing(r.headers["set-cookie"])
