"""Read side of the team's project list.

Core selects bypass the ORM soft-delete listener, so `projects.deleted_at` is filtered by hand.
"""

import uuid
from typing import Any

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.queries.projects.list_projects.model import ProjectListItem, ProjectSort, SortDirection

SORT_EXPRESSIONS: dict[ProjectSort, Any] = {
    ProjectSort.KEY: projects.c.key,
    ProjectSort.NAME: func.lower(projects.c.name),
}


def filter_conditions(team_id: uuid.UUID, text: str) -> list[ColumnElement[bool]]:
    """The team's live projects, narrowed to those matching `text` when there is one."""
    conditions = [projects.c.team_id == team_id, projects.c.deleted_at.is_(None)]
    if text:
        conditions.append(matches_text(text))
    return conditions


def matches_text(text: str) -> ColumnElement[bool]:
    """The key or name holds `text`, ignoring case; `%` and `_` match literally."""
    return or_(
        *(column.icontains(text, autoescape=True) for column in (projects.c.key, projects.c.name))
    )


class SqlProjectListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        text: str,
        sort: ProjectSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[ProjectListItem], bool]:
        expression = SORT_EXPRESSIONS[sort]
        ordered = expression.desc() if direction is SortDirection.DESC else expression.asc()
        stmt = (
            select(projects.c.id, projects.c.team_id, projects.c.key, projects.c.name)
            .where(*filter_conditions(team_id, text))
            # Keys are unique within a team, so ending on the key makes the order total.
            .order_by(ordered, projects.c.key.asc())
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [ProjectListItem(**row) for row in rows[:limit]], len(rows) > limit
