"""Read side of opening a task by its key: the task joined to the user it is assigned to.

Core selects bypass the ORM soft-delete listener, so `tasks.deleted_at` is filtered by hand.
"""

import uuid

from sqlalchemy import RowMapping, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.persistence.tables import tasks
from app.modules.users.persistence.tables import users
from app.queries.tasks.get_task_by_key.model import Assignee, TaskDetail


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
        return to_task_detail(row) if row is not None else None


def to_task_detail(row: RowMapping) -> TaskDetail:
    """The row's task columns, with its two assignee columns grouped into an `Assignee`.

    `tasks.assignee_id` is a foreign key, so an assigned task always joins to its user.
    """
    fields = dict(row)
    assignee_id, assignee_name = fields.pop("assignee_id"), fields.pop("assignee_name")
    assignee = Assignee(assignee_id, assignee_name) if assignee_id is not None else None
    return TaskDetail(**fields, assignee=assignee)
