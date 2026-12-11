"""Read side of the org's tag list. Tags are never soft-deleted, so there is no `deleted_at`."""

import uuid
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.persistence.tables import tags
from app.queries.tags.list_tags.model import ActiveFilter, SortDirection, TagListItem, TagSort

NAME_ORDER = func.lower(tags.c.name)

# Ascending puts active tags first: true before false.
SORT_EXPRESSIONS: dict[TagSort, Any] = {
    TagSort.NAME: NAME_ORDER,
    TagSort.ACTIVE: tags.c.is_active.is_(False),
}


def filter_conditions(
    org_id: uuid.UUID, text: str, active: ActiveFilter
) -> list[ColumnElement[bool]]:
    """The org's tags, narrowed to `active`'s state and to names holding `text`."""
    conditions = [tags.c.org_id == org_id]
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

    async def list_for_org(
        self,
        org_id: uuid.UUID,
        *,
        text: str,
        active: ActiveFilter,
        sort: TagSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TagListItem], bool]:
        stmt = (
            select(tags.c.id, tags.c.org_id, tags.c.name, tags.c.color, tags.c.is_active)
            .where(*filter_conditions(org_id, text, active))
            .order_by(*order_by(sort, direction))
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [TagListItem(**row) for row in rows[:limit]], len(rows) > limit
