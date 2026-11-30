import uuid
from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
async def _purge_committed_orgs(db_client: AsyncClient) -> AsyncIterator[None]:
    """These requests commit for real; other DB tests expect empty org-related tables."""
    yield
    async with get_sessionmaker()() as session:
        for table in ("audit_log", "memberships", "organizations"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)


async def _auth(c: AsyncClient) -> dict[str, str]:
    email = f"{uuid.uuid4().hex}@example.com"
    r = await c.post(
        "/api/auth.register", json={"email": email, "password": "s3cretpass", "full_name": "Al"}
    )
    assert r.status_code == 200
    r = await c.post("/api/auth.login", json={"email": email, "password": "s3cretpass"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _slug() -> str:
    return f"org-{uuid.uuid4().hex[:12]}"


async def test_create_returns_org_with_owner_role(db_client: AsyncClient) -> None:
    headers = await _auth(db_client)
    slug = _slug()
    r = await db_client.post(
        "/api/orgs.create", json={"name": "Acme Inc", "slug": slug}, headers=headers
    )
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["org"]["name"] == "Acme Inc"
    assert body["org"]["slug"] == slug
    assert body["org"]["role"] == "owner"
    uuid.UUID(body["org"]["id"])


async def test_create_trims_name(db_client: AsyncClient) -> None:
    headers = await _auth(db_client)
    r = await db_client.post(
        "/api/orgs.create", json={"name": "  Acme  ", "slug": _slug()}, headers=headers
    )
    assert r.status_code == 200
    assert r.json()["org"]["name"] == "Acme"


async def test_duplicate_slug_is_409_slug_taken(db_client: AsyncClient) -> None:
    headers = await _auth(db_client)
    slug = _slug()
    first = await db_client.post(
        "/api/orgs.create", json={"name": "One", "slug": slug}, headers=headers
    )
    assert first.status_code == 200
    second = await db_client.post(
        "/api/orgs.create", json={"name": "Two", "slug": slug}, headers=headers
    )
    assert second.status_code == 409
    assert second.json()["ok"] is False
    assert second.json()["error"] == "slug_taken"


@pytest.mark.parametrize(
    "slug",
    ["ab", "a" * 41, "Acme", "has_underscore", "-lead", "trail-", "dou--ble", "has space", ""],
)
async def test_bad_slug_is_422(db_client: AsyncClient, slug: str) -> None:
    headers = await _auth(db_client)
    r = await db_client.post(
        "/api/orgs.create", json={"name": "Acme", "slug": slug}, headers=headers
    )
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
async def test_bad_name_is_422(db_client: AsyncClient, name: str) -> None:
    headers = await _auth(db_client)
    r = await db_client.post(
        "/api/orgs.create", json={"name": name, "slug": _slug()}, headers=headers
    )
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


async def test_unknown_field_is_422(db_client: AsyncClient) -> None:
    headers = await _auth(db_client)
    r = await db_client.post(
        "/api/orgs.create", json={"name": "Acme", "slug": _slug(), "x": 1}, headers=headers
    )
    assert r.status_code == 422


async def test_without_bearer_is_401(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/orgs.create", json={"name": "Acme", "slug": _slug()})
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_get_is_405(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/orgs.create")
    assert r.status_code == 405
