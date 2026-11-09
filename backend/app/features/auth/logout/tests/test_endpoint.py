import uuid

import pytest
from httpx import AsyncClient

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


async def test_no_cookie_ok_and_clears(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/auth.logout", json={})
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert _is_clearing(r.headers["set-cookie"])


async def test_unknown_cookie_ok_and_clears(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/auth.logout", json={}, headers=_cookie("garbage"))
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert _is_clearing(r.headers["set-cookie"])


async def test_logout_then_refresh_fails_and_twice_ok(db_client: AsyncClient) -> None:
    raw = await _login(db_client)
    r = await db_client.post("/api/auth.logout", json={}, headers=_cookie(raw))
    assert r.status_code == 200
    assert _is_clearing(r.headers["set-cookie"])
    db_client.cookies.clear()

    r = await db_client.post("/api/auth.refresh", json={}, headers=_cookie(raw))
    assert r.status_code == 401

    r = await db_client.post("/api/auth.logout", json={}, headers=_cookie(raw))
    assert r.status_code == 200
    assert r.json() == {"ok": True}
