import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.user import User
from app.queries.users.list_people.model import Person, PersonOrg
from app.queries.users.list_people.query import SqlPeopleQuery
from app.shared.domain.permissions import Role
from tests.helpers.db import (
    insert_membership,
    insert_organization,
    insert_user,
    insert_workspace,
)

pytestmark = pytest.mark.db


async def _people(
    session: AsyncSession, of: User, text: str = "", limit: int = 20
) -> tuple[list[Person], bool]:
    return await SqlPeopleQuery(session).list_for_workspace_of(of.id, text=text, limit=limit)


async def test_lists_the_workspace_by_name_each_with_their_orgs(db_session: AsyncSession) -> None:
    ws = (await insert_workspace(db_session)).id
    zoe = await insert_user(db_session, full_name="zoe", workspace_id=ws)
    ann = await insert_user(db_session, full_name="Ann", workspace_id=ws)
    await insert_user(db_session, full_name="Gone", workspace_id=ws, is_active=False)
    await insert_user(db_session, full_name="Elsewhere")  # the "Test" workspace
    fern = await insert_organization(db_session, name="Fernwood", workspace_id=ws)
    aurora = await insert_organization(db_session, name="aurora", workspace_id=ws)
    await insert_membership(db_session, ann.id, fern.id, Role.VIEWER)
    await insert_membership(db_session, ann.id, aurora.id, Role.OWNER)

    people, has_more = await _people(db_session, zoe)

    assert people == [
        Person(
            ann.id,
            ann.email,
            "Ann",
            [
                PersonOrg(aurora.id, "aurora", aurora.slug, Role.OWNER),
                PersonOrg(fern.id, "Fernwood", fern.slug, Role.VIEWER),
            ],
        ),
        Person(zoe.id, zoe.email, "zoe", []),
    ]
    assert has_more is False


async def test_search_matches_name_or_email_ignoring_case(db_session: AsyncSession) -> None:
    ws = (await insert_workspace(db_session)).id
    ann = await insert_user(db_session, "ann@blue.test", full_name="Ann Lee", workspace_id=ws)
    bob = await insert_user(db_session, "bob@LEEDS.test", full_name="Bob", workspace_id=ws)
    await insert_user(db_session, "cy@blue.test", full_name="Cy", workspace_id=ws)

    people, _ = await _people(db_session, ann, text="lee")

    assert [p.user_id for p in people] == [ann.id, bob.id]


async def test_limit_cuts_the_list_and_says_more_follow(db_session: AsyncSession) -> None:
    ws = (await insert_workspace(db_session)).id
    a = await insert_user(db_session, full_name="A", workspace_id=ws)
    for name in ("B", "C"):
        await insert_user(db_session, full_name=name, workspace_id=ws)

    people, has_more = await _people(db_session, a, limit=2)

    assert [p.full_name for p in people] == ["A", "B"]
    assert has_more is True


async def test_unknown_user_sees_nobody(db_session: AsyncSession) -> None:
    ghost = User(email="ghost@x.test", full_name="Ghost", workspace_id=uuid.uuid4())

    assert await _people(db_session, ghost) == ([], False)
    assert await SqlPeopleQuery(db_session).count_workspace_of(ghost.id) == 0


async def test_count_is_the_whole_workspace_inactive_people_included(
    db_session: AsyncSession,
) -> None:
    ws = (await insert_workspace(db_session)).id
    ann = await insert_user(db_session, full_name="Ann", workspace_id=ws)
    await insert_user(db_session, full_name="Gone", workspace_id=ws, is_active=False)
    await insert_user(db_session, full_name="Elsewhere")  # the "Test" workspace

    assert await SqlPeopleQuery(db_session).count_workspace_of(ann.id) == 2
