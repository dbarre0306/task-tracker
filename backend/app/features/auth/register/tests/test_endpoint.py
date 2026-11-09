import uuid
from typing import Any

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.db


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "email": f"{uuid.uuid4().hex}@x.com",
        "password": "s3cretpass",
        "full_name": "Alice",
    }
    body.update(overrides)
    return body


async def test_register_ok(db_client: AsyncClient) -> None:
    body = _body(email=f"  {uuid.uuid4().hex}@X.com ", full_name="  Alice  ")
    r = await db_client.post("/api/auth.register", json=body)
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["user"]["email"] == body["email"].strip().lower()
    assert data["user"]["full_name"] == "Alice"
    assert isinstance(data["user"]["id"], int)
    assert "password" not in data["user"]
    assert "password_hash" not in r.text


async def test_duplicate_email_case_insensitive(db_client: AsyncClient) -> None:
    local = uuid.uuid4().hex
    first = await db_client.post("/api/auth.register", json=_body(email=f"{local}@x.com"))
    assert first.status_code == 200
    second = await db_client.post("/api/auth.register", json=_body(email=f"{local.upper()}@X.com"))
    assert second.status_code == 409
    assert second.json()["error"] == "email_taken"


@pytest.mark.parametrize(
    "overrides",
    [
        {"password": "1234567"},
        {"password": "x" * 129},
        {"full_name": ""},
        {"full_name": "   "},
        {"unknown": 1},
        {"email": "abc"},
        {"email": "a@b@c"},
        {"email": "@x.com"},
        {"email": "a@"},
        {"email": "ab"},
    ],
)
async def test_invalid_arguments(db_client: AsyncClient, overrides: dict[str, Any]) -> None:
    r = await db_client.post("/api/auth.register", json=_body(**overrides))
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


async def test_password_length_is_counted_raw(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/auth.register", json=_body(password=" abcdef "))
    assert r.status_code == 200
    r = await db_client.post("/api/auth.register", json=_body(password="        a"))
    assert r.status_code == 200
