import uuid
from datetime import date, timedelta

import pytest
from httpx import AsyncClient

from app.shared.domain.permissions import Role
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]

TODAY = date(2027, 3, 15)


async def _team_with_late_task(c: AsyncClient, owner: AuthedUser) -> str:
    slug = f"acme-{uuid.uuid4().hex[:6]}"
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": slug}, headers=owner.headers
    )
    team_id: str = r.json()["team"]["id"]
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
        headers=owner.headers,
    )
    r = await c.post(
        "/api/tasks.create",
        json={
            "project_id": r.json()["project"]["id"],
            "title": "Late",
            "assignee_id": str(owner.id),
            "due_date": str(TODAY - timedelta(days=1)),
            "priority": "urgent",
        },
        headers=owner.headers,
    )
    assert r.status_code == 200, r.text
    return team_id


async def test_an_owner_sees_their_tasks_and_their_teams(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _team_with_late_task(db_client, owner)

    r = await db_client.get(
        "/api/dashboard.get", params={"today": str(TODAY)}, headers=owner.headers
    )

    assert r.status_code == 200
    body = r.json()
    late = body["mine"]["overdue"]["tasks"][0]
    assert late["key"] == "API-1"
    assert late["project"] == {"key": "API", "name": "Public API"}
    assert late["team"]["id"] == team_id
    assert late["assignee"]["id"] == str(owner.id)
    assert body["mine"]["overdue"]["total"] == 1
    assert body["mine"]["wip"][0]["wip_limit"] == 3
    assert [o["id"] for o in body["owned"]["teams"]] == [team_id]
    assert body["owned"]["pressing"]["tasks"][0]["key"] == "API-1"
    assert body["owned"]["workload"][0]["overdue"] == 1
    assert body["owned"]["workload"][0]["is_active"] is True
    assert body["owned"]["unassigned"] == []


async def test_an_owner_sees_their_teams_unassigned_tasks(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _team_with_late_task(db_client, owner)
    r = await db_client.get(
        "/api/projects.list", params={"team_id": team_id}, headers=owner.headers
    )
    project_id = r.json()["projects"][0]["id"]
    r = await db_client.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": "Up for grabs"},
        headers=owner.headers,
    )
    assert r.status_code == 200, r.text

    r = await db_client.get(
        "/api/dashboard.get", params={"today": str(TODAY)}, headers=owner.headers
    )

    [unassigned] = r.json()["owned"]["unassigned"]
    assert unassigned["team"]["id"] == team_id
    assert (unassigned["open"], unassigned["in_progress"], unassigned["overdue"]) == (1, 0, 0)


async def test_someone_in_no_team_has_an_empty_dashboard(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)

    r = await db_client.get(
        "/api/dashboard.get", params={"today": str(TODAY)}, headers=user.headers
    )

    assert r.status_code == 200
    assert r.json()["mine"]["overdue"] == {"tasks": [], "total": 0}
    assert r.json()["owned"] is None


async def test_a_team_the_caller_is_not_in_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _team_with_late_task(db_client, owner)
    stranger = await register_and_login(db_client)

    r = await db_client.get(
        "/api/dashboard.get",
        params={"today": str(TODAY), "team_id": team_id},
        headers=stranger.headers,
    )

    assert r.status_code == 404


async def test_a_contributor_gets_no_owner_sections(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _team_with_late_task(db_client, owner)
    member = await register_and_login(db_client)
    r = await db_client.post(
        "/api/teams.addMember",
        json={"team_id": team_id, "user_id": str(member.id), "role": Role.CONTRIBUTOR.value},
        headers=owner.headers,
    )
    assert r.status_code == 200, r.text

    r = await db_client.get(
        "/api/dashboard.get", params={"today": str(TODAY)}, headers=member.headers
    )

    assert r.json()["owned"] is None


async def test_today_is_required(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.get("/api/dashboard.get", headers=user.headers)
    assert r.status_code == 422


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/dashboard.get", json={}, headers=user.headers)
    assert r.status_code == 405
