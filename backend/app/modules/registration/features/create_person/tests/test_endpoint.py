import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import get_sessionmaker

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_workspaces")]

PASSWORD = "s3cretpass"


async def _register(c: AsyncClient, full_name: str, workspace: str) -> dict[str, str]:
    """Sign up a visitor (their workspace gets the sample teams) and return their auth header."""
    body = {"full_name": full_name, "workspace_name": workspace, "password": PASSWORD}
    r = await c.post("/api/auth.register", json=body)
    assert r.status_code == 200, r.text
    return await _login(c, r.json()["user"]["email"])


async def _login(c: AsyncClient, email: str) -> dict[str, str]:
    r = await c.post("/api/auth.login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _create(c: AsyncClient, headers: dict[str, str], full_name: str) -> Any:
    return await c.post("/api/users.create", json={"full_name": full_name}, headers=headers)


async def _viewer_email(workspace_slug: str) -> str:
    """A sample colleague who is only ever a viewer or contributor, never an owner."""
    async with get_sessionmaker()() as session:
        email = await session.scalar(
            text(
                "SELECT u.email FROM users u JOIN workspaces w ON w.id = u.workspace_id"
                " WHERE w.slug = :slug AND NOT EXISTS (SELECT 1 FROM memberships m"
                " WHERE m.user_id = u.id AND m.role = 'owner') LIMIT 1"
            ),
            {"slug": workspace_slug},
        )
    assert email is not None
    return str(email)


async def test_an_owner_creates_someone_who_signs_in_with_their_password(
    db_client: AsyncClient,
) -> None:
    headers = await _register(db_client, "Dana Barre", "Blue Harbor")

    r = await _create(db_client, headers, "  Jo Quinn ")

    assert r.status_code == 200, r.text
    user = r.json()["user"]
    assert (user["email"], user["full_name"]) == ("jquinn@blueharbor.test", "Jo Quinn")
    uuid.UUID(user["id"])
    await _login(db_client, "jquinn@blueharbor.test")


async def test_the_same_name_twice_gets_a_numbered_address(db_client: AsyncClient) -> None:
    headers = await _register(db_client, "Dana Barre", "Blue Harbor")

    first = await _create(db_client, headers, "Jo Quinn")
    second = await _create(db_client, headers, "Jo Quinn")

    assert first.json()["user"]["email"] == "jquinn@blueharbor.test"
    assert second.json()["user"]["email"] == "jquinn2@blueharbor.test"


async def test_someone_who_owns_no_team_is_denied(db_client: AsyncClient) -> None:
    await _register(db_client, "Dana Barre", "Blue Harbor")
    colleague = await _login(db_client, await _viewer_email("blueharbor"))

    r = await _create(db_client, colleague, "Jo Quinn")

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"


async def test_the_person_joins_the_creators_workspace_only(db_client: AsyncClient) -> None:
    blue = await _register(db_client, "Dana Barre", "Blue Harbor")
    await _register(db_client, "Sam Stone", "Red Kite")

    r = await _create(db_client, blue, "Jo Quinn")

    async with get_sessionmaker()() as session:
        slug = await session.scalar(
            text(
                "SELECT w.slug FROM users u JOIN workspaces w ON w.id = u.workspace_id"
                " WHERE u.id = :id"
            ),
            {"id": r.json()["user"]["id"]},
        )
    assert slug == "blueharbor"


@pytest.mark.parametrize("full_name", ["", "   ", "x" * 101])
async def test_a_blank_or_long_name_is_422(db_client: AsyncClient, full_name: str) -> None:
    headers = await _register(db_client, "Dana Barre", "Blue Harbor")
    assert (await _create(db_client, headers, full_name)).status_code == 422


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/users.create", json={"full_name": "Jo Quinn"})
    assert r.status_code == 401
