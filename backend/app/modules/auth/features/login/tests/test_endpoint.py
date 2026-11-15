import uuid

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.db


async def _register(c: AsyncClient) -> str:
    email = f"{uuid.uuid4().hex}@example.com"
    r = await c.post(
        "/api/auth.register", json={"email": email, "password": "s3cretpass", "full_name": "Al"}
    )
    assert r.status_code == 200
    return email


async def test_login_ok_normalizes_email_and_sets_cookie(db_client: AsyncClient) -> None:
    email = await _register(db_client)
    r = await db_client.post(
        "/api/auth.login", json={"email": f" {email.upper()} ", "password": "s3cretpass"}
    )
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["access_token"]
    assert data["user"]["email"] == email
    cookie = r.headers["set-cookie"]
    assert cookie.startswith("refresh_token=")
    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie
    assert "Path=/api" in cookie
    assert "Max-Age=604800" in cookie


async def test_bad_credentials_401(db_client: AsyncClient) -> None:
    email = await _register(db_client)
    r = await db_client.post("/api/auth.login", json={"email": email, "password": "nope-nope"})
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_credentials"
    assert "set-cookie" not in r.headers


async def test_sixth_attempt_is_rate_limited(db_client: AsyncClient) -> None:
    email = await _register(db_client)
    for _ in range(5):
        r = await db_client.post("/api/auth.login", json={"email": email, "password": "bad-pass1"})
        assert r.status_code == 401
    r = await db_client.post("/api/auth.login", json={"email": email, "password": "bad-pass1"})
    assert r.status_code == 429
    assert r.json()["error"] == "ratelimited"
    assert "retry-after" in r.headers


async def test_password_is_not_stripped(db_client: AsyncClient) -> None:
    email = f"{uuid.uuid4().hex}@example.com"
    r = await db_client.post(
        "/api/auth.register",
        json={"email": email, "password": "  pass word  ", "full_name": "Al"},
    )
    assert r.status_code == 200
    ok = await db_client.post("/api/auth.login", json={"email": email, "password": "  pass word  "})
    assert ok.status_code == 200
    bad = await db_client.post("/api/auth.login", json={"email": email, "password": "pass word"})
    assert bad.status_code == 401
    assert bad.json()["error"] == "invalid_credentials"
