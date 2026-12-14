import uuid

import pytest
from httpx import AsyncClient

from tests.helpers.http import create_account, register_and_login

pytestmark = pytest.mark.db


async def test_anyone_signed_in_lists_the_people_of_their_workspace(
    db_client: AsyncClient,
) -> None:
    user = await register_and_login(db_client)  # in the shared "Test" workspace
    name = f"Colleague {uuid.uuid4().hex[:8]}"  # other tests' users share that workspace
    colleague_id, colleague_email = await create_account(full_name=name)

    r = await db_client.get("/api/users.list", params={"search": name}, headers=user.headers)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["people"] == [
        {"user_id": str(colleague_id), "email": colleague_email, "full_name": name, "teams": []}
    ]
    assert body["has_more"] is False
    assert body["people_count"] >= 2  # the caller and the colleague, whatever the search
    assert body["people_limit"] == 50


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/users.list")
    assert r.status_code == 401


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    assert (
        await db_client.post("/api/users.list", json={}, headers=user.headers)
    ).status_code == 405


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"search": "x" * 201}])
async def test_out_of_range_arguments_are_422(
    db_client: AsyncClient, params: dict[str, str | int]
) -> None:
    user = await register_and_login(db_client)
    r = await db_client.get("/api/users.list", params=params, headers=user.headers)
    assert r.status_code == 422
