"""Read side of the dashboard: open tasks across the orgs a user is in.

Core selects on a `Table` bypass the ORM soft-delete listener, so deleted tasks and projects are
filtered here by hand. Organizations and memberships are never soft-deleted.
"""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy import ColumnElement, Select, and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.persistence.tables import memberships, organizations
from app.modules.projects.persistence.tables import projects
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.modules.users.persistence.tables import users
from app.queries.dashboard.get_dashboard.model import (
    OPEN_STATUSES,
    PRESSING_PRIORITIES,
    DashboardTask,
    DueDay,
    MemberLoad,
    MyWork,
    OrgRef,
    OrgWip,
    OwnedOrgs,
    Scope,
    TaskList,
)
from app.shared.domain.permissions import Role

# Urgent first when sorted descending.
PRIORITY_RANK = case({p.value: rank for rank, p in enumerate(Priority)}, value=tasks.c.priority)
OPEN = [s.value for s in OPEN_STATUSES]


def orgs_of(user_id: uuid.UUID, scope: Scope, roles: Collection[Role] | None = None) -> Select[Any]:
    """The ids of the orgs in `scope` the user is in (with one of `roles`, when given)."""
    stmt = select(memberships.c.org_id).where(memberships.c.user_id == user_id)
    if scope.org_id is not None:
        stmt = stmt.where(memberships.c.org_id == scope.org_id)
    if roles is not None:
        stmt = stmt.where(memberships.c.role.in_([r.value for r in roles]))
    return stmt


def is_live_open_task() -> ColumnElement[bool]:
    """Not deleted, in a project that isn't deleted, and neither done nor cancelled."""
    return and_(
        tasks.c.deleted_at.is_(None),
        projects.c.deleted_at.is_(None),
        tasks.c.status.in_(OPEN),
    )


def is_overdue(scope: Scope) -> ColumnElement[bool]:
    return tasks.c.due_date < scope.today


def is_due_soon(scope: Scope) -> ColumnElement[bool]:
    """Due today or in the next six days."""
    return tasks.c.due_date.between(scope.today, scope.due_soon_until)


def is_due_this_week_or_earlier(scope: Scope) -> ColumnElement[bool]:
    """Already in the overdue or due-soon list, so kept out of the others."""
    return func.coalesce(tasks.c.due_date <= scope.due_soon_until, False)


def open_tasks_in(org_ids: Select[Any]) -> Select[Any]:
    """Open tasks of live projects in the given orgs, each with its project, org and assignee,
    and `total`: how many match before any limit."""
    return (
        select(
            tasks.c.id,
            tasks.c.key,
            tasks.c.title,
            tasks.c.status,
            tasks.c.priority,
            tasks.c.due_date,
            projects.c.key.label("project_key"),
            projects.c.name.label("project_name"),
            organizations.c.id.label("org_id"),
            organizations.c.name.label("org_name"),
            organizations.c.slug.label("org_slug"),
            tasks.c.assignee_id,
            users.c.full_name.label("assignee_name"),
            func.count().over().label("total"),
        )
        .select_from(
            tasks.join(projects, projects.c.id == tasks.c.project_id)
            .join(organizations, organizations.c.id == projects.c.org_id)
            .outerjoin(users, users.c.id == tasks.c.assignee_id)
        )
        .where(is_live_open_task(), projects.c.org_id.in_(org_ids))
    )


# Orders, most pressing first; the key breaks ties so a list is stable.
BY_DUE_DATE = (tasks.c.due_date.asc(), PRIORITY_RANK.desc(), tasks.c.key)
BY_PRIORITY = (PRIORITY_RANK.desc(), tasks.c.due_date.asc().nulls_last(), tasks.c.key)
UNASSIGNED_FIRST = (tasks.c.assignee_id.is_not(None), *BY_PRIORITY)


class SqlDashboardQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def my_work(self, user_id: uuid.UUID, scope: Scope) -> MyWork:
        mine = open_tasks_in(orgs_of(user_id, scope)).where(tasks.c.assignee_id == user_id)
        later = ~is_due_this_week_or_earlier(scope)
        return MyWork(
            overdue=await self._list(mine.where(is_overdue(scope)), BY_DUE_DATE, scope),
            due_soon=await self._list(mine.where(is_due_soon(scope)), BY_DUE_DATE, scope),
            in_progress=await self._list(
                mine.where(tasks.c.status == TaskStatus.IN_PROGRESS.value, later),
                BY_PRIORITY,
                scope,
            ),
            up_next=await self._list(
                mine.where(tasks.c.status == TaskStatus.TODO.value, later), BY_PRIORITY, scope
            ),
            wip=await self._wip(user_id, scope),
            due_days=await self._due_days(user_id, scope),
        )

    async def owned_orgs(
        self, user_id: uuid.UUID, scope: Scope, roles: frozenset[Role]
    ) -> OwnedOrgs | None:
        owned = orgs_of(user_id, scope, roles)
        stmt = (
            select(organizations.c.id, organizations.c.name, organizations.c.slug)
            .where(organizations.c.id.in_(owned))
            .order_by(func.lower(organizations.c.name), organizations.c.id)
        )
        orgs = [OrgRef(r.id, r.name, r.slug) for r in (await self._session.execute(stmt)).all()]
        if not orgs:
            return None
        everyone = open_tasks_in(owned)
        pressing = tasks.c.priority.in_([p.value for p in PRESSING_PRIORITIES])
        return OwnedOrgs(
            orgs=orgs,
            overdue=await self._list(everyone.where(is_overdue(scope)), BY_DUE_DATE, scope),
            pressing=await self._list(everyone.where(pressing), UNASSIGNED_FIRST, scope),
            workload=await self._workload(owned, scope),
        )

    async def _list(
        self, stmt: Select[Any], order: tuple[ColumnElement[Any], ...], scope: Scope
    ) -> TaskList:
        rows = (await self._session.execute(stmt.order_by(*order).limit(scope.limit))).all()
        found = [
            DashboardTask(
                r.id,
                r.key,
                r.title,
                TaskStatus(r.status),
                Priority(r.priority),
                r.due_date,
                r.project_key,
                r.project_name,
                r.org_id,
                r.org_name,
                r.org_slug,
                r.assignee_id,
                r.assignee_name,
            )
            for r in rows
        ]
        return TaskList(found, rows[0].total if rows else 0)

    async def _wip(self, user_id: uuid.UUID, scope: Scope) -> list[OrgWip]:
        """The user's in-progress count in each of their orgs in scope, with their limit."""
        in_progress = (
            select(func.count())
            .select_from(tasks.join(projects, projects.c.id == tasks.c.project_id))
            .where(
                is_live_open_task(),
                projects.c.org_id == memberships.c.org_id,
                tasks.c.assignee_id == user_id,
                tasks.c.status == TaskStatus.IN_PROGRESS.value,
            )
            .scalar_subquery()
        )
        stmt = (
            select(
                organizations.c.id,
                organizations.c.name,
                organizations.c.slug,
                in_progress.label("in_progress"),
                memberships.c.wip_limit,
            )
            .select_from(
                memberships.join(organizations, organizations.c.id == memberships.c.org_id)
            )
            .where(memberships.c.org_id.in_(orgs_of(user_id, scope)))
            .where(memberships.c.user_id == user_id)
            .order_by(func.lower(organizations.c.name), organizations.c.id)
        )
        return [
            OrgWip(r.id, r.name, r.slug, r.in_progress, r.wip_limit)
            for r in (await self._session.execute(stmt)).all()
        ]

    async def _due_days(self, user_id: uuid.UUID, scope: Scope) -> list[DueDay]:
        """How many of the user's open tasks fall due on each day of the strip."""
        stmt = (
            select(tasks.c.due_date, func.count().label("due"))
            .select_from(tasks.join(projects, projects.c.id == tasks.c.project_id))
            .where(
                is_live_open_task(),
                projects.c.org_id.in_(orgs_of(user_id, scope)),
                tasks.c.assignee_id == user_id,
                tasks.c.due_date.between(scope.today, scope.strip_until),
            )
            .group_by(tasks.c.due_date)
            .order_by(tasks.c.due_date)
        )
        return [DueDay(r.due_date, r.due) for r in (await self._session.execute(stmt)).all()]

    async def _workload(self, owned: Select[Any], scope: Scope) -> list[MemberLoad]:
        """Each active member of the owned orgs with their open, in-progress and overdue
        counts there, the busiest first within each org."""
        counts = (
            select(
                tasks.c.assignee_id,
                projects.c.org_id,
                func.count().label("open"),
                func.count()
                .filter(tasks.c.status == TaskStatus.IN_PROGRESS.value)
                .label("in_progress"),
                func.count().filter(is_overdue(scope)).label("overdue"),
            )
            .select_from(tasks.join(projects, projects.c.id == tasks.c.project_id))
            .where(is_live_open_task(), projects.c.org_id.in_(owned))
            .group_by(tasks.c.assignee_id, projects.c.org_id)
            .subquery()
        )
        open_ = func.coalesce(counts.c.open, 0)
        in_progress = func.coalesce(counts.c.in_progress, 0)
        overdue = func.coalesce(counts.c.overdue, 0)
        stmt = (
            select(
                organizations.c.id.label("org_id"),
                organizations.c.name.label("org_name"),
                organizations.c.slug.label("org_slug"),
                users.c.id.label("user_id"),
                users.c.full_name,
                open_.label("open"),
                in_progress.label("in_progress"),
                overdue.label("overdue"),
                memberships.c.wip_limit,
            )
            .select_from(
                memberships.join(organizations, organizations.c.id == memberships.c.org_id)
                .join(users, users.c.id == memberships.c.user_id)
                .outerjoin(
                    counts,
                    and_(
                        counts.c.assignee_id == memberships.c.user_id,
                        counts.c.org_id == memberships.c.org_id,
                    ),
                )
            )
            .where(memberships.c.org_id.in_(owned), users.c.is_active.is_(True))
            .order_by(
                func.lower(organizations.c.name),
                organizations.c.id,
                overdue.desc(),
                in_progress.desc(),
                open_.desc(),
                func.lower(users.c.full_name),
                users.c.id,
            )
        )
        return [
            MemberLoad(
                r.org_id,
                r.org_name,
                r.org_slug,
                r.user_id,
                r.full_name,
                r.open,
                r.in_progress,
                r.overdue,
                r.wip_limit,
            )
            for r in (await self._session.execute(stmt)).all()
        ]
