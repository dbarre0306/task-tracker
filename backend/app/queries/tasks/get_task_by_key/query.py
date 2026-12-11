"""Read side of opening a task by its key: the task joined to the user it is assigned to.

Core selects bypass the ORM soft-delete listener, so `tasks.deleted_at` is filtered by hand.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection
from dataclasses import replace

from sqlalchemy import RowMapping, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.persistence.tables import tags
from app.modules.tasks.persistence.tables import task_tags, tasks
from app.modules.users.persistence.tables import users
from app.queries.tasks.get_task_by_key.model import Assignee, TaskDetail, TaskTag


class SqlTaskDetailQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_number(self, project_id: uuid.UUID, number: int) -> TaskDetail | None:
        stmt = (
            select(
                tasks.c.id,
                tasks.c.project_id,
                tasks.c.number,
                tasks.c.key,
                tasks.c.title,
                tasks.c.description,
                tasks.c.status,
                tasks.c.priority,
                tasks.c.reporter_id,
                tasks.c.assignee_id,
                users.c.full_name.label("assignee_name"),
                tasks.c.due_date,
                tasks.c.version,
            )
            .select_from(tasks.outerjoin(users, users.c.id == tasks.c.assignee_id))
            .where(
                tasks.c.project_id == project_id,
                tasks.c.number == number,
                tasks.c.deleted_at.is_(None),
            )
        )
        row = (await self._session.execute(stmt)).mappings().one_or_none()
        if row is None:
            return None
        [task] = with_tags([to_task_detail(row)], await tags_by_task(self._session, [row.id]))
        return task


def to_task_detail(row: RowMapping) -> TaskDetail:
    """The row's task columns, with its two assignee columns grouped into an `Assignee`.

    `tasks.assignee_id` is a foreign key, so an assigned task always joins to its user.
    """
    fields = dict(row)
    assignee_id, assignee_name = fields.pop("assignee_id"), fields.pop("assignee_name")
    assignee = Assignee(assignee_id, assignee_name) if assignee_id is not None else None
    return TaskDetail(**fields, assignee=assignee)


async def tags_by_task(
    session: AsyncSession, task_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, tuple[TaskTag, ...]]:
    """The tags of each of the tasks, by name: one query however many tasks there are."""
    if not task_ids:
        return {}
    stmt = (
        select(task_tags.c.task_id, tags.c.id, tags.c.name, tags.c.color, tags.c.is_active)
        .join(tags, tags.c.id == task_tags.c.tag_id)
        .where(task_tags.c.task_id.in_(task_ids))
        .order_by(func.lower(tags.c.name), tags.c.id)
    )
    found: dict[uuid.UUID, list[TaskTag]] = defaultdict(list)
    for row in await session.execute(stmt):
        found[row.task_id].append(TaskTag(row.id, row.name, row.color, row.is_active))
    return {task_id: tuple(tags_) for task_id, tags_ in found.items()}


def with_tags(
    items: list[TaskDetail], tags_of: dict[uuid.UUID, tuple[TaskTag, ...]]
) -> list[TaskDetail]:
    """Each item with its tags put in (none when it has none)."""
    return [replace(item, tags=tags_of.get(item.id, ())) for item in items]
