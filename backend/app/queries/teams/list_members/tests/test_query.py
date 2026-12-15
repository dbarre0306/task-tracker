import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import TaskStatus
from app.queries.teams.list_members.model import Member
from app.queries.teams.list_members.query import SqlMemberListQuery
from app.shared.domain.permissions import Role
from tests.helpers.db import (
    insert_membership,
    insert_project,
    insert_task,
    insert_team,
    insert_user,
)
from tests.helpers.factories import make_membership

pytestmark = pytest.mark.db


async def test_lists_each_member_with_their_user_details_and_role(
    db_session: AsyncSession,
) -> None:
    ann = await insert_user(db_session, full_name="Ann Lee")
    team = await insert_team(db_session)
    await insert_membership(db_session, ann.id, team.id, Role.CONTRIBUTOR)

    members = await SqlMemberListQuery(db_session).list_for_team(team.id)

    assert members == [Member(ann.id, ann.email, "Ann Lee", Role.CONTRIBUTOR, 3)]


async def test_is_scoped_to_the_team_and_ordered_by_join_time(db_session: AsyncSession) -> None:
    first = await insert_user(db_session)
    second = await insert_user(db_session)
    outsider = await insert_user(db_session)
    team = await insert_team(db_session)
    other_team = await insert_team(db_session)
    early, late = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, tzinfo=UTC)
    # Inserted out of order on purpose.
    for user, when in ((second, late), (first, early)):
        db_session.add(make_membership(user.id, team.id, Role.CONTRIBUTOR, created_at=when))
    await db_session.flush()
    await insert_membership(db_session, outsider.id, other_team.id)

    members = await SqlMemberListQuery(db_session).list_for_team(team.id)

    assert [m.user_id for m in members] == [first.id, second.id]


async def test_unknown_team_has_no_members(db_session: AsyncSession) -> None:
    assert await SqlMemberListQuery(db_session).list_for_team(uuid.uuid4()) == []


async def test_counts_each_members_open_tasks_in_the_teams_live_projects(
    db_session: AsyncSession,
) -> None:
    ann = await insert_user(db_session)
    bob = await insert_user(db_session)
    team = await insert_team(db_session)
    other_team = await insert_team(db_session)
    for user in (ann, bob):
        await insert_membership(db_session, user.id, team.id, Role.CONTRIBUTOR)
    project = await insert_project(db_session, team.id)
    gone = await insert_project(db_session, team.id, key="OLD")
    elsewhere = await insert_project(db_session, other_team.id, key="ELS")
    n = iter(range(1, 100))
    for status in (TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE, TaskStatus.CANCELLED):
        await insert_task(
            db_session, project.id, ann.id, next(n), status=status, assignee_id=ann.id
        )
    deleted = await insert_task(db_session, project.id, ann.id, next(n), assignee_id=ann.id)
    deleted.deleted_at = datetime(2026, 1, 1, tzinfo=UTC)
    await insert_task(db_session, gone.id, ann.id, next(n), assignee_id=ann.id)
    gone.deleted_at = datetime(2026, 1, 1, tzinfo=UTC)
    await insert_task(db_session, elsewhere.id, ann.id, next(n), assignee_id=ann.id)
    await db_session.flush()

    members = await SqlMemberListQuery(db_session).list_for_team(team.id)

    assert {m.user_id: m.open_tasks for m in members} == {ann.id: 2, bob.id: 0}
