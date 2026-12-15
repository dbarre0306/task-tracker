"""Read side of the team's member list: memberships joined to the users who hold them."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.modules.tasks.domain.task import TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.modules.teams.persistence.tables import memberships
from app.modules.users.persistence.tables import users
from app.queries.teams.list_members.model import Member


class SqlMemberListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_team(self, team_id: uuid.UUID) -> list[Member]:
        # Memberships and users have no `deleted_at`; tasks and projects do, filtered here.
        open_tasks = (
            select(func.count())
            .select_from(tasks.join(projects, projects.c.id == tasks.c.project_id))
            .where(
                tasks.c.assignee_id == memberships.c.user_id,
                tasks.c.status.in_([s.value for s in TaskStatus if not s.is_finished]),
                tasks.c.deleted_at.is_(None),
                projects.c.team_id == memberships.c.team_id,
                projects.c.deleted_at.is_(None),
            )
            .scalar_subquery()
        )
        stmt = (
            select(
                memberships.c.user_id,
                users.c.email,
                users.c.full_name,
                memberships.c.role,
                memberships.c.wip_limit,
                open_tasks.label("open_tasks"),
            )
            .select_from(memberships.join(users, users.c.id == memberships.c.user_id))
            .where(memberships.c.team_id == team_id)
            .order_by(memberships.c.created_at, memberships.c.id)
        )
        return [Member(**row) for row in (await self._session.execute(stmt)).mappings()]
