"""Read side of the team's tag list, with how many tasks have each tag.

Tags have no `deleted_at` (a deleted tag is gone), but tasks and projects do, so the count
filters them by hand.
"""

import uuid
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.modules.tags.persistence.tables import tags
from app.modules.tasks.persistence.tables import task_tags, tasks
from app.queries.tags.list_tags.model import ActiveFilter, SortDirection, TagListItem, TagSort

NAME_ORDER = func.lower(tags.c.name)

# Ascending puts active tags first: true before false.
SORT_EXPRESSIONS: dict[TagSort, Any] = {
    TagSort.NAME: NAME_ORDER,
    TagSort.ACTIVE: tags.c.is_active.is_(False),
}


def task_count() -> Any:
    """The number of live tasks in live projects that have the tag (a correlated count)."""
    return (
        select(func.count())
        .select_from(
            task_tags.join(tasks, tasks.c.id == task_tags.c.task_id).join(
                projects, projects.c.id == tasks.c.project_id
            )
        )
        .where(
            task_tags.c.tag_id == tags.c.id,
            tasks.c.deleted_at.is_(None),
            projects.c.deleted_at.is_(None),
        )
        .scalar_subquery()
        .label("task_count")
    )


def filter_conditions(
    team_id: uuid.UUID, text: str, active: ActiveFilter
) -> list[ColumnElement[bool]]:
    """The team's tags, narrowed to `active`'s state and to names holding `text`."""
    conditions = [tags.c.team_id == team_id]
    if active is not ActiveFilter.ALL:
        conditions.append(tags.c.is_active.is_(active is ActiveFilter.ACTIVE))
    if text:
        # `%` and `_` in the search match literally.
        conditions.append(tags.c.name.icontains(text, autoescape=True))
    return conditions


def order_by(sort: TagSort, direction: SortDirection) -> list[Any]:
    """The sort column, then the name (A to Z) for the active sort, then the id: a total order."""
    expression = SORT_EXPRESSIONS[sort]
    first = expression.desc() if direction is SortDirection.DESC else expression.asc()
    then_name = [NAME_ORDER.asc()] if sort is TagSort.ACTIVE else []
    return [first, *then_name, tags.c.id.asc()]


class SqlTagListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        text: str,
        active: ActiveFilter,
        sort: TagSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TagListItem], bool]:
        stmt = (
            select(
                tags.c.id,
                tags.c.team_id,
                tags.c.name,
                tags.c.color,
                tags.c.is_active,
                task_count(),
            )
            .where(*filter_conditions(team_id, text, active))
            .order_by(*order_by(sort, direction))
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [TagListItem(**row) for row in rows[:limit]], len(rows) > limit
