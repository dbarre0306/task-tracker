import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_projects")]


async def _create_org(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/orgs.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(org_id), role)
        await commit_session(session)


async def _create(c: AsyncClient, user: AuthedUser, org_id: str, key: str) -> None:
    r = await c.post(
        "/api/projects.create",
        json={"org_id": org_id, "name": f"Project {key}", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200


async def _list(c: AsyncClient, user: AuthedUser, org_id: str, **params: str | int) -> Response:
    return await c.get(
        "/api/projects.list", params={"org_id": org_id, **params}, headers=user.headers
    )


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_lists_the_projects_alphabetically(
    db_client: AsyncClient, role: Role
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    for key in ("WEB", "API", "OPS"):
        await _create(db_client, owner, org_id, key)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(org_id, member, role)

    r = await _list(db_client, member, org_id)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert [(p["key"], p["name"]) for p in body["projects"]] == [
        ("API", "Project API"),
        ("OPS", "Project OPS"),
        ("WEB", "Project WEB"),
    ]
    assert set(body["projects"][0]) == {"id", "org_id", "key", "name"}
    assert {p["org_id"] for p in body["projects"]} == {org_id}


async def test_pages_through_the_list_until_no_cursor_is_left(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    for key in ("EE", "BB", "DD", "AA", "CC"):
        await _create(db_client, owner, org_id, key)

    seen: list[list[str]] = []
    cursor = ""
    while True:
        body = (await _list(db_client, owner, org_id, limit=2, cursor=cursor)).json()
        seen.append([p["key"] for p in body["projects"]])
        cursor = body["response_metadata"]["next_cursor"]
        if not cursor:
            break

    assert seen == [["AA", "BB"], ["CC", "DD"], ["EE"]]


async def test_exact_fit_last_page_has_no_cursor(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    for key in ("AA", "BB"):
        await _create(db_client, owner, org_id, key)

    body = (await _list(db_client, owner, org_id, limit=2)).json()

    assert [p["key"] for p in body["projects"]] == ["AA", "BB"]
    assert body["response_metadata"] == {"next_cursor": ""}


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}])
async def test_out_of_range_limit_is_422(db_client: AsyncClient, params: dict[str, int]) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _list(db_client, owner, org_id, **params)

    assert r.status_code == 422


@pytest.mark.parametrize("cursor", ["%%%garbage", "bm90LWpzb24", "WzFd"])
async def test_bad_cursor_is_rejected(db_client: AsyncClient, cursor: str) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _list(db_client, owner, org_id, cursor=cursor)

    assert 400 <= r.status_code < 500
    assert r.json()["error"] == "invalid_cursor"


async def test_org_without_projects_lists_none(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _list(db_client, owner, org_id)

    assert r.status_code == 200
    assert r.json()["projects"] == []


async def test_other_orgs_projects_are_not_listed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_org = await _create_org(db_client, owner, "acme")
    second_org = await _create_org(db_client, owner, "globex")
    await _create(db_client, owner, first_org, "API")
    await _create(db_client, owner, second_org, "WEB")

    r = await _list(db_client, owner, first_org)

    assert [p["key"] for p in r.json()["projects"]] == ["API"]


async def test_non_member_and_unknown_org_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _create(db_client, owner, org_id, "API")

    foreign = await _list(db_client, outsider, org_id)
    unknown = await _list(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert "projects" not in foreign.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/projects.list", params={"org_id": str(uuid.uuid4())})
    assert r.status_code == 401


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/projects.list", json={}, headers=user.headers)
    assert r.status_code == 405


async def test_missing_or_malformed_org_id_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    missing = await db_client.get("/api/projects.list", headers=user.headers)
    malformed = await _list(db_client, user, "nope")
    assert missing.status_code == malformed.status_code == 422


async def test_deleted_projects_drop_out_of_the_list_and_its_pages(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    for key in ("API", "OPS", "WEB"):
        await _create(db_client, owner, org_id, key)
    deleted = await db_client.post(
        "/api/projects.delete", json={"org_id": org_id, "key": "OPS"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    first = (await _list(db_client, owner, org_id, limit=1)).json()
    second = (
        await _list(
            db_client, owner, org_id, limit=1, cursor=first["response_metadata"]["next_cursor"]
        )
    ).json()

    assert [p["key"] for p in first["projects"]] == ["API"]
    assert [p["key"] for p in second["projects"]] == ["WEB"]
    assert second["response_metadata"]["next_cursor"] == ""
