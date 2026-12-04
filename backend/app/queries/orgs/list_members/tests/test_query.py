import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.queries.orgs.list_members.model import Member
from app.queries.orgs.list_members.query import SqlMemberListQuery
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_organization, insert_user
from tests.helpers.factories import make_membership

pytestmark = pytest.mark.db


async def test_lists_each_member_with_their_user_details_and_role(
    db_session: AsyncSession,
) -> None:
    ann = await insert_user(db_session, full_name="Ann Lee")
    org = await insert_organization(db_session)
    await insert_membership(db_session, ann.id, org.id, Role.CONTRIBUTOR)

    members = await SqlMemberListQuery(db_session).list_for_org(org.id)

    assert members == [Member(ann.id, ann.email, "Ann Lee", Role.CONTRIBUTOR, 3)]


async def test_is_scoped_to_the_org_and_ordered_by_join_time(db_session: AsyncSession) -> None:
    first = await insert_user(db_session)
    second = await insert_user(db_session)
    outsider = await insert_user(db_session)
    org = await insert_organization(db_session)
    other_org = await insert_organization(db_session)
    early, late = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, tzinfo=UTC)
    # Inserted out of order on purpose.
    for user, when in ((second, late), (first, early)):
        db_session.add(make_membership(user.id, org.id, Role.CONTRIBUTOR, created_at=when))
    await db_session.flush()
    await insert_membership(db_session, outsider.id, other_org.id)

    members = await SqlMemberListQuery(db_session).list_for_org(org.id)

    assert [m.user_id for m in members] == [first.id, second.id]


async def test_unknown_org_has_no_members(db_session: AsyncSession) -> None:
    assert await SqlMemberListQuery(db_session).list_for_org(uuid.uuid4()) == []
