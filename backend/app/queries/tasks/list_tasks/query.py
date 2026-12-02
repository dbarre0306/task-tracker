"""Read side of the task table: tasks joined to the users the tasks are assigned to.

This package may read every module's tables so one SQL statement can join across them, but it
never writes and never touches repositories, handlers or features (see `.importlinter`). Core
selects on a `Table` bypass the ORM soft-delete listener, so every table that has a `deleted_at`
column is filtered here by hand.
"""

import uuid

from sqlalchemy import RowMapping, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.persistence.tables import tasks
from app.modules.users.persistence.tables import users
from app.persistence.keyset import encode_cursor, parse_cursor
from app.queries.tasks.list_tasks.model import Assignee, TaskListItem
from app.shared.domain.errors import DomainValidationError

MAX_TASK_NUMBER = 2**31 - 1  # `tasks.number` is a 32-bit integer


class SqlTaskListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[TaskListItem], str]:
        # Numbers are unique within a project, so the number alone is a total order.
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
            )
            .select_from(tasks.outerjoin(users, users.c.id == tasks.c.assignee_id))
            .where(tasks.c.project_id == project_id, tasks.c.deleted_at.is_(None))
            .order_by(tasks.c.number.desc())
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(tasks.c.number < parse_number_cursor(cursor))
        rows = (await self._session.execute(stmt)).mappings().all()
        page = [to_task_list_item(row) for row in rows[:limit]]
        if len(rows) <= limit:
            return page, ""
        return page, encode_cursor([str(page[-1].number)])


def to_task_list_item(row: RowMapping) -> TaskListItem:
    """The row's task columns, with its two assignee columns grouped into an `Assignee`.

    `tasks.assignee_id` is a foreign key, so an assigned task always joins to its user.
    """
    fields = dict(row)
    assignee_id, assignee_name = fields.pop("assignee_id"), fields.pop("assignee_name")
    assignee = Assignee(assignee_id, assignee_name) if assignee_id is not None else None
    return TaskListItem(**fields, assignee=assignee)


def parse_number_cursor(cursor: str) -> int:
    """The task number a cursor stands for; a number no task could have is an invalid cursor."""
    (number,) = parse_cursor(cursor, int)
    if not 1 <= number <= MAX_TASK_NUMBER:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.")
    return int(number)
