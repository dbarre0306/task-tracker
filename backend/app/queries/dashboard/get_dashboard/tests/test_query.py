import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.domain.organization import Organization
from app.modules.tasks.domain.task import Priority, TaskStatus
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
    insert_organization,
    insert_project,
    insert_task,
    insert_user,
    insert_workspace,
)

pytestmark = pytest.mark.db

TODAY = date(2027, 3, 15)
MANAGERS = roles_that_can(Action.ORG_MANAGE)


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


def titles(found: TaskList) -> list[str]:
    return [t.title for t in found.tasks]


@dataclass
class World:
    me: User
    ann: User
    acme: Organization
    """I own it."""
    beta: Organization
    """I'm a contributor."""


async def _world(session: AsyncSession) -> World:
    """Me (owner of Acme, contributor in Beta), Ann (in both) and an org I'm not in, with
    tasks in each, some that must never show: finished, deleted or in a deleted project."""
    ws = (await insert_workspace(session)).id
    me = await insert_user(session, full_name="Me", workspace_id=ws)
    ann = await insert_user(session, full_name="Ann", workspace_id=ws)
    acme = await insert_organization(session, name="Acme", workspace_id=ws)
    beta = await insert_organization(session, name="Beta", workspace_id=ws)
    other = await insert_organization(session, name="Other", workspace_id=ws)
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
    await task(elsewhere.id, "not my org", assignee_id=me.id, due_date=day(-3))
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


async def test_my_work_splits_my_open_tasks_into_lists_that_dont_overlap(
    db_session: AsyncSession,
) -> None:
    w = await _world(db_session)

    mine = await SqlDashboardQuery(db_session).my_work(w.me.id, Scope(TODAY, None, 10))

    assert titles(mine.overdue) == ["late", "later late"]
    assert titles(mine.due_soon) == ["soon"]
    assert titles(mine.in_progress) == ["doing"]
    assert titles(mine.up_next) == ["urgent", "in two weeks", "someday"]
    assert mine.due_days == [DueDay(day(2), 1), DueDay(day(13), 1)]
    assert [(x.org_name, x.in_progress, x.wip_limit) for x in mine.wip] == [
        ("Acme", 2, 3),
        ("Beta", 0, 3),
    ]
    late = mine.overdue.tasks[1]
    assert (late.project_key, late.org_slug, late.assignee_name) == ("WEB", w.beta.slug, "Me")


async def test_a_list_sends_its_first_limit_and_counts_them_all(db_session: AsyncSession) -> None:
    w = await _world(db_session)

    mine = await SqlDashboardQuery(db_session).my_work(w.me.id, Scope(TODAY, None, 1))

    assert titles(mine.overdue) == ["late"]
    assert mine.overdue.total == 2


async def test_one_org_only(db_session: AsyncSession) -> None:
    w = await _world(db_session)

    mine = await SqlDashboardQuery(db_session).my_work(w.me.id, Scope(TODAY, w.beta.id, 10))

    assert titles(mine.overdue) == ["later late"]
    assert [x.org_name for x in mine.wip] == ["Beta"]


async def test_owned_orgs_covers_everyone_in_the_orgs_i_own_only(
    db_session: AsyncSession,
) -> None:
    w = await _world(db_session)

    owned = await SqlDashboardQuery(db_session).owned_orgs(
        w.me.id, Scope(TODAY, None, 10), MANAGERS
    )

    assert owned is not None
    assert [o.name for o in owned.orgs] == ["Acme"]
    assert titles(owned.overdue) == ["ann late", "late"]
    # Unassigned first, then by priority.
    assert titles(owned.pressing) == ["nobody's", "urgent", "ann late"]
    assert [(m.name, m.open, m.in_progress, m.overdue) for m in owned.workload] == [
        ("Me", 6, 2, 1),
        ("Ann", 1, 0, 1),
    ]


async def test_owned_orgs_is_none_when_i_own_none_in_scope(db_session: AsyncSession) -> None:
    w = await _world(db_session)

    query = SqlDashboardQuery(db_session)

    assert await query.owned_orgs(w.me.id, Scope(TODAY, w.beta.id, 10), MANAGERS) is None
