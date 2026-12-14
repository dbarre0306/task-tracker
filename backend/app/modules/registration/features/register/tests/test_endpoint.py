from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import get_sessionmaker

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_workspaces")]


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "full_name": "Dana Barre",
        "workspace_name": "Blue Harbor",
        "password": "s3cretpass",
    }
    body.update(overrides)
    return body


async def _login(client: AsyncClient, email: str, password: str = "s3cretpass") -> dict[str, str]:
    r = await client.post("/api/auth.login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def test_register_returns_the_made_up_email(db_client: AsyncClient) -> None:
    body = _body(full_name="  Dana Barre ", workspace_name="  Blue   Harbor ")
    r = await db_client.post("/api/auth.register", json=body)

    assert r.status_code == 200, r.text
    user = r.json()["user"]
    assert (user["email"], user["full_name"]) == ("dbarre@blueharbor.test", "Dana Barre")
    assert "password" not in r.text


async def test_new_workspace_has_the_sample_teams_owned_by_the_visitor(
    db_client: AsyncClient,
) -> None:
    await db_client.post("/api/auth.register", json=_body())
    headers = await _login(db_client, "dbarre@blueharbor.test")

    r = await db_client.get("/api/teams.list", headers=headers)

    teams = r.json()["teams"]
    assert sorted((o["name"], o["role"]) for o in teams) == [
        ("Aurora Orbital", "owner"),
        ("Fernwood Coffee Roasters", "owner"),
    ]


async def test_colleagues_sign_in_with_the_visitors_password(db_client: AsyncClient) -> None:
    await db_client.post("/api/auth.register", json=_body(password="  my pass  "))

    headers = await _login(db_client, "oadeyemi@blueharbor.test", "  my pass  ")

    r = await db_client.get("/api/teams.list", headers=headers)
    assert [(o["name"], o["role"]) for o in r.json()["teams"]] == [("Aurora Orbital", "viewer")]


async def test_workspace_names_that_read_the_same_are_taken(db_client: AsyncClient) -> None:
    first = await db_client.post("/api/auth.register", json=_body())
    assert first.status_code == 200

    second = await db_client.post(
        "/api/auth.register", json=_body(full_name="Ann Other", workspace_name="blueharbor")
    )

    assert second.status_code == 409
    assert second.json()["error"] == "workspace_taken"


async def test_too_few_letters_is_rejected(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/auth.register", json=_body(workspace_name="a-b"))

    assert r.status_code == 409
    assert r.json()["error"] == "workspace_name_invalid"


async def test_workspaces_cannot_reach_each_other(db_client: AsyncClient) -> None:
    await db_client.post("/api/auth.register", json=_body())
    await db_client.post(
        "/api/auth.register", json=_body(full_name="Sam Stone", workspace_name="Red Kite")
    )
    headers = await _login(db_client, "dbarre@blueharbor.test")
    [aurora] = [
        o
        for o in (await db_client.get("/api/teams.list", headers=headers)).json()["teams"]
        if o["slug"] == "aurora-orbital"
    ]

    async with get_sessionmaker()() as session:
        stranger_id = await session.scalar(
            text("SELECT id FROM users WHERE email = 'sstone@redkite.test'")
        )

    r = await db_client.post(
        "/api/teams.addMember",
        json={"team_id": aurora["id"], "user_id": str(stranger_id), "role": "viewer"},
        headers=headers,
    )

    assert r.status_code == 409
    assert r.json()["error"] == "user_not_found"


async def test_sample_tasks_fill_the_projects(db_client: AsyncClient) -> None:
    await db_client.post("/api/auth.register", json=_body())

    async with get_sessionmaker()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT p.key, count(*) FROM tasks t JOIN projects p ON p.id = t.project_id"
                    " JOIN teams o ON o.id = p.team_id"
                    " JOIN workspaces w ON w.id = o.workspace_id"
                    " WHERE w.slug = 'blueharbor' GROUP BY p.key"
                )
            )
        ).all()

    assert sorted(rows) == [
        ("GSN", 25),
        ("MCC", 25),
        ("MOB", 25),
        ("ROAST", 25),
        ("SHOP", 25),
        ("TELEM", 25),
    ]


@pytest.mark.parametrize(
    "overrides",
    [
        {"password": "1234567"},
        {"password": "x" * 129},
        {"full_name": ""},
        {"full_name": "   "},
        {"workspace_name": ""},
        {"workspace_name": "x" * 41},
        {"email": "a@x.com"},
    ],
)
async def test_invalid_arguments(db_client: AsyncClient, overrides: dict[str, Any]) -> None:
    r = await db_client.post("/api/auth.register", json=_body(**overrides))
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"
