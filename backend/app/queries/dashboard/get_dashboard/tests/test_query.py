import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.modules.teams.domain.team import Team
from app.modules.users.domain.user import User
from app.queries.dashboard.get_dashboard.model import (
    DueDay,
    Scope,
    TaskList,
    roles_that_can,
)
from app.queries.dashboard.get_dashboard.query import SqlDashboardQuery
from app.shared.domain.permissions import Action, Role
from tests.helpers.db import (
    insert_membership,
    insert_project,
    insert_task,
    insert_team,
    insert_user,
    insert_workspace,
)

pytestmark = pytest.mark.db

TODAY = date(2027, 3, 15)
MANAGERS = roles_that_can(Action.TEAM_MANAGE)


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


def titles(found: TaskList) -> list[str]:
    return [t.title for t in found.tasks]


@dataclass
class World:
    me: User
    ann: User
    acme: Team
    """I own it."""
    beta: Team
    """I'm a contributor."""


async def _world(session: AsyncSession) -> World:
    """Me (owner of Acme, contributor in Beta), Ann (in both) and a team I'm not in, with
    tasks in each, some that must never show: finished, deleted or in a deleted project."""
    ws = (await insert_workspace(session)).id
    me = await insert_user(session, full_name="Me", workspace_id=ws)
    ann = await insert_user(session, full_name="Ann", workspace_id=ws)
    acme = await insert_team(session, name="Acme", workspace_id=ws)
    beta = await insert_team(session, name="Beta", workspace_id=ws)
    other = await insert_team(session, name="Other", workspace_id=ws)
    await insert_membership(session, me.id, acme.id, Role.OWNER)
    await insert_membership(session, ann.id, acme.id, Role.CONTRIBUTOR)
    await insert_membership(session, me.id, beta.id, Role.CONTRIBUTOR)
    await insert_membership(session, ann.id, beta.id, Role.OWNER)
    await insert_membership(session, ann.id, other.id, Role.OWNER)
    api = await insert_project(session, acme.id)
    web = await insert_project(session, beta.id, "WEB", "Website")
    gone = await insert_project(session, acme.id, "OLD", "Old")
    gone.deleted_at = datetime(2027, 1, 1, tzinfo=UTC)
    elsewhere = await insert_project(session, other.id, "OTH", "Other")
    n = iter(range(1, 100))

    async def task(project_id: uuid.UUID, title: str, **kw: object) -> None:
        await insert_task(session, project_id, ann.id, next(n), title=title, **kw)

    # Mine.
    await task(api.id, "late", assignee_id=me.id, due_date=day(-2))
    await task(web.id, "later late", assignee_id=me.id, due_date=day(-1), priority=Priority.HIGH)
    await task(api.id, "soon", assignee_id=me.id, due_date=day(2), status=TaskStatus.IN_PROGRESS)
    await task(api.id, "doing", assignee_id=me.id, status=TaskStatus.IN_PROGRESS)
    await task(api.id, "urgent", assignee_id=me.id, priority=Priority.URGENT)
    await task(api.id, "someday", assignee_id=me.id, due_date=day(20), priority=Priority.LOW)
    await task(api.id, "in two weeks", assignee_id=me.id, due_date=day(13))
    # Never shown.
    await task(api.id, "finished", assignee_id=me.id, due_date=day(-3), status=TaskStatus.DONE)
    await task(gone.id, "in a deleted project", assignee_id=me.id, due_date=day(-3))
    await task(elsewhere.id, "not my team", assignee_id=me.id, due_date=day(-3))
    deleted = await insert_task(
        session, api.id, ann.id, next(n), title="deleted", assignee_id=me.id, due_date=day(-3)
    )
    deleted.deleted_at = datetime(2027, 1, 1, tzinfo=UTC)
    # Others'.
    await task(api.id, "ann late", assignee_id=ann.id, due_date=day(-5), priority=Priority.HIGH)
    await task(api.id, "nobody's", priority=Priority.URGENT)
    await task(web.id, "ann late in beta", assignee_id=ann.id, due_date=day(-5))
    await session.flush()
    return World(me, ann, acme, beta)


async def test_my_work_lists_every_task_in_progress_and_splits_the_rest_by_due_date(
    db_session: AsyncSession,
) -> None:
    w = await _world(db_session)

    mine = await SqlDashboardQuery(db_session).my_work(w.me.id, Scope(TODAY, None, 10))

    assert titles(mine.overdue) == ["late", "later late"]
    assert titles(mine.due_soon) == ["soon"]
    assert titles(mine.in_progress) == ["soon", "doing"]
    assert titles(mine.up_next) == ["urgent", "in two weeks", "someday"]
    assert mine.due_days == [DueDay(day(2), 1), DueDay(day(13), 1)]
    assert [(x.team_name, x.in_progress, x.wip_limit) for x in mine.wip] == [
        ("Acme", 2, 3),
        ("Beta", 0, 3),
    ]
    late = mine.overdue.tasks[1]
    assert (late.project_key, late.team_slug, late.assignee_name) == ("WEB", w.beta.slug, "Me")


async def test_a_list_sends_its_first_limit_and_counts_them_all(db_session: AsyncSession) -> None:
    w = await _world(db_session)

    mine = await SqlDashboardQuery(db_session).my_work(w.me.id, Scope(TODAY, None, 1))

    assert titles(mine.overdue) == ["late"]
    assert mine.overdue.total == 2


async def test_one_team_only(db_session: AsyncSession) -> None:
    w = await _world(db_session)

    mine = await SqlDashboardQuery(db_session).my_work(w.me.id, Scope(TODAY, w.beta.id, 10))

    assert titles(mine.overdue) == ["later late"]
    assert [x.team_name for x in mine.wip] == ["Beta"]


async def test_owned_teams_covers_everyone_in_the_teams_i_own_only(
    db_session: AsyncSession,
) -> None:
    w = await _world(db_session)

    owned = await SqlDashboardQuery(db_session).owned_teams(
        w.me.id, Scope(TODAY, None, 10), MANAGERS
    )

    assert owned is not None
    assert [o.name for o in owned.teams] == ["Acme"]
    assert titles(owned.overdue) == ["ann late", "late"]
    # Unassigned first, then by priority.
    assert titles(owned.pressing) == ["nobody's", "urgent", "ann late"]
    assert [(m.name, m.open, m.in_progress, m.overdue) for m in owned.workload] == [
        ("Me", 6, 2, 1),
        ("Ann", 1, 0, 1),
    ]
    assert [(u.team_name, u.open, u.in_progress, u.overdue) for u in owned.unassigned] == [
        ("Acme", 1, 0, 0)
    ]


async def test_owned_teams_is_none_when_i_own_none_in_scope(db_session: AsyncSession) -> None:
    w = await _world(db_session)

    query = SqlDashboardQuery(db_session)

    assert await query.owned_teams(w.me.id, Scope(TODAY, w.beta.id, 10), MANAGERS) is None


async def test_inactive_members_show_after_the_active_ones_only_while_they_have_open_tasks(
    db_session: AsyncSession,
) -> None:
    w = await _world(db_session)
    api = await insert_project(db_session, w.acme.id, "INA", "Inactive")
    bo = await insert_user(db_session, full_name="Bo", is_active=False)
    cy = await insert_user(db_session, full_name="Cy", is_active=False)
    for user in (bo, cy):
        await insert_membership(db_session, user.id, w.acme.id, Role.CONTRIBUTOR)
    await insert_task(db_session, api.id, w.me.id, 1, assignee_id=bo.id, due_date=day(-9))
    await insert_task(db_session, api.id, w.me.id, 2, assignee_id=cy.id, status=TaskStatus.DONE)
    await db_session.flush()

    owned = await SqlDashboardQuery(db_session).owned_teams(
        w.me.id, Scope(TODAY, None, 10), MANAGERS
    )

    assert owned is not None
    assert [(m.name, m.is_active, m.open, m.overdue) for m in owned.workload] == [
        ("Me", True, 6, 1),
        ("Ann", True, 1, 1),
        ("Bo", False, 1, 1),
    ]


async def test_unassigned_counts_each_owned_teams_open_tasks_with_no_assignee(
    db_session: AsyncSession,
) -> None:
    w = await _world(db_session)
    api = await insert_project(db_session, w.acme.id, "UNA", "Unassigned")
    await insert_task(db_session, api.id, w.me.id, 1, status=TaskStatus.IN_PROGRESS)
    await insert_task(db_session, api.id, w.me.id, 2, due_date=day(-1))
    await insert_task(db_session, api.id, w.me.id, 3, status=TaskStatus.CANCELLED)
    await db_session.flush()

    query = SqlDashboardQuery(db_session)
    owned = await query.owned_teams(w.me.id, Scope(TODAY, None, 10), MANAGERS)

    assert owned is not None
    assert [(u.team_name, u.open, u.in_progress, u.overdue) for u in owned.unassigned] == [
        ("Acme", 3, 1, 1)
    ]
