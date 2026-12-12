"""Read side of the task table: tasks joined to the users the tasks are assigned to.

This package may read every module's tables so one SQL statement can join across them, but it
never writes and never touches repositories, handlers or features (see `.importlinter`). Core
selects on a `Table` bypass the ORM soft-delete listener, so every table that has a `deleted_at`
column is filtered here by hand.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection
from dataclasses import replace
from typing import Any

from sqlalchemy import ColumnElement, RowMapping, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.persistence.tables import tags
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.modules.tasks.persistence.tables import task_tags, tasks
from app.modules.users.persistence.tables import users
from app.queries.tasks.list_tasks.model import (
    UNASSIGNED,
    Assignee,
    SortDirection,
    TaskFilter,
    TaskListItem,
    TaskSort,
    TaskTag,
)


def enum_rank(column: ColumnElement[Any], order: type[Priority] | type[TaskStatus]) -> Any:
    """A column of enum values as their position in the enum, so they sort by meaning."""
    return case({member.value: rank for rank, member in enumerate(order)}, value=column)


SORT_EXPRESSIONS: dict[TaskSort, Any] = {
    TaskSort.KEY: tasks.c.number,
    TaskSort.TITLE: func.lower(tasks.c.title),
    TaskSort.ASSIGNEE: func.lower(users.c.full_name),
    TaskSort.STATUS: enum_rank(tasks.c.status, TaskStatus),
    TaskSort.PRIORITY: enum_rank(tasks.c.priority, Priority),
    TaskSort.DUE_DATE: tasks.c.due_date,
}


def is_live() -> ColumnElement[bool]:
    return tasks.c.deleted_at.is_(None)


def is_deleted() -> ColumnElement[bool]:
    return tasks.c.deleted_at.is_not(None)


def filter_conditions(filters: TaskFilter) -> list[ColumnElement[bool]]:
    """The `WHERE` terms: live or deleted tasks, then one term per filter that is set."""
    conditions: list[ColumnElement[bool]] = [is_deleted() if filters.deleted else is_live()]
    if filters.status is not None:
        conditions.append(tasks.c.status == filters.status.value)
    if filters.priority is not None:
        conditions.append(tasks.c.priority == filters.priority.value)
    if filters.assignee == UNASSIGNED:
        conditions.append(tasks.c.assignee_id.is_(None))
    elif filters.assignee is not None:
        conditions.append(tasks.c.assignee_id == filters.assignee)
    if filters.text:
        conditions.append(matches_text(filters.text))
    if filters.tags:
        conditions.append(has_any_tag(filters.tags))
    return conditions


def matches_text(text: str) -> ColumnElement[bool]:
    """The key or title holds `text`, ignoring case; `%` and `_` match literally."""
    return or_(
        *(column.icontains(text, autoescape=True) for column in (tasks.c.key, tasks.c.title))
    )


def has_any_tag(tag_ids: frozenset[uuid.UUID]) -> ColumnElement[bool]:
    """The task has at least one of the tags (an EXISTS, so a task with two matches shows once)."""
    return (
        select(task_tags.c.task_id)
        .where(task_tags.c.task_id == tasks.c.id, task_tags.c.tag_id.in_(tag_ids))
        .exists()
    )


class SqlTaskListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_project(
        self,
        project_id: uuid.UUID,
        *,
        filters: TaskFilter,
        sort: TaskSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TaskListItem], bool]:
        expression = SORT_EXPRESSIONS[sort]
        ordered = expression.desc() if direction is SortDirection.DESC else expression.asc()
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
                tasks.c.deleted_at,
            )
            .select_from(tasks.outerjoin(users, users.c.id == tasks.c.assignee_id))
            .where(tasks.c.project_id == project_id, *filter_conditions(filters))
            # Numbers are unique within a project, so ending on one makes the order total.
            .order_by(ordered.nulls_last(), tasks.c.number.asc())
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        items = [to_task_list_item(row) for row in rows[:limit]]
        tags_of = await tags_by_task(self._session, [item.id for item in items])
        return with_tags(items, tags_of), len(rows) > limit


def to_task_list_item(row: RowMapping) -> TaskListItem:
    """The row's task columns, with its two assignee columns grouped into an `Assignee`.

    `tasks.assignee_id` is a foreign key, so an assigned task always joins to its user.
    """
    fields = dict(row)
    assignee_id, assignee_name = fields.pop("assignee_id"), fields.pop("assignee_name")
    assignee = Assignee(assignee_id, assignee_name) if assignee_id is not None else None
    return TaskListItem(**fields, assignee=assignee)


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
    items: list[TaskListItem], tags_of: dict[uuid.UUID, tuple[TaskTag, ...]]
) -> list[TaskListItem]:
    """Each item with its tags put in (none when it has none)."""
    return [replace(item, tags=tags_of.get(item.id, ())) for item in items]
