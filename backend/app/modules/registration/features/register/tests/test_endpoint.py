from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.modules.registration.domain.sample_workspace import WIP_LIMIT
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
        ("Digital", "owner"),
        ("Roastery", "owner"),
    ]


async def test_colleagues_sign_in_with_the_visitors_password(db_client: AsyncClient) -> None:
    await db_client.post("/api/auth.register", json=_body(password="  my pass  "))

    headers = await _login(db_client, "oadeyemi@blueharbor.test", "  my pass  ")

    r = await db_client.get("/api/teams.list", headers=headers)
    assert [(o["name"], o["role"]) for o in r.json()["teams"]] == [("Roastery", "viewer")]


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
    [roastery] = [
        o
        for o in (await db_client.get("/api/teams.list", headers=headers)).json()["teams"]
        if o["slug"] == "roastery"
    ]

    async with get_sessionmaker()() as session:
        stranger_id = await session.scalar(
            text("SELECT id FROM users WHERE email = 'sstone@redkite.test'")
        )

    r = await db_client.post(
        "/api/teams.addMember",
        json={"team_id": roastery["id"], "user_id": str(stranger_id), "role": "viewer"},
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
        ("MOB", 25),
        ("ROAST", 25),
        ("SHOP", 25),
    ]


async def test_no_sample_member_is_past_their_wip_limit(db_client: AsyncClient) -> None:
    await db_client.post("/api/auth.register", json=_body())

    async with get_sessionmaker()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT m.wip_limit, count(t.id) AS in_progress FROM memberships m"
                    " JOIN teams o ON o.id = m.team_id"
                    " JOIN workspaces w ON w.id = o.workspace_id"
                    " LEFT JOIN projects p ON p.team_id = m.team_id"
                    " LEFT JOIN tasks t ON t.project_id = p.id AND t.assignee_id = m.user_id"
                    "  AND t.status = 'in_progress'"
                    " WHERE w.slug = 'blueharbor' GROUP BY m.id, m.wip_limit"
                )
            )
        ).all()

    assert len(rows) == 10  # each team: the visitor and four colleagues
    assert all(limit == WIP_LIMIT for limit, _ in rows)
    assert all(in_progress <= limit for limit, in_progress in rows)


async def test_sample_teams_have_tags_on_some_of_their_tasks(db_client: AsyncClient) -> None:
    await db_client.post("/api/auth.register", json=_body())

    async with get_sessionmaker()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT o.slug, g.name, g.is_active, count(tt.task_id) FROM tags g"
                    " JOIN teams o ON o.id = g.team_id"
                    " JOIN workspaces w ON w.id = o.workspace_id"
                    " LEFT JOIN task_tags tt ON tt.tag_id = g.id"
                    " WHERE w.slug = 'blueharbor' GROUP BY o.slug, g.name, g.is_active"
                )
            )
        ).all()

    assert sorted((slug, name, active) for slug, name, active, _ in rows) == [
        ("digital", "accessibility", True),
        ("digital", "bug", True),
        ("digital", "customer request", True),
        ("digital", "holiday launch", False),
        ("digital", "quick win", True),
        ("roastery", "food safety", True),
        ("roastery", "maintenance", True),
        ("roastery", "needs budget", True),
        ("roastery", "training", True),
    ]
    assert all(task_count > 0 for *_, task_count in rows)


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
