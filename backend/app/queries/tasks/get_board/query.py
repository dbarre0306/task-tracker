"""Read side of the board: a project's live tasks with the names of their assignees.

Core selects on a `Table` bypass the ORM soft-delete listener, so deleted tasks are filtered here
by hand.
"""

import uuid

from sqlalchemy import RowMapping, case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.modules.users.persistence.tables import users
from app.queries.tasks.get_board.model import Assignee, BoardCard

STATUS_RANK = case({s.value: rank for rank, s in enumerate(TaskStatus)}, value=tasks.c.status)


class SqlBoardQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def cards(self, project_id: uuid.UUID, limit: int) -> tuple[list[BoardCard], bool]:
        stmt = (
            select(
                tasks.c.id,
                tasks.c.number,
                tasks.c.key,
                tasks.c.title,
                tasks.c.status,
                tasks.c.priority,
                tasks.c.position,
                tasks.c.assignee_id,
                users.c.full_name.label("assignee_name"),
                tasks.c.due_date,
            )
            .select_from(tasks.outerjoin(users, users.c.id == tasks.c.assignee_id))
            .where(tasks.c.project_id == project_id, tasks.c.deleted_at.is_(None))
            .order_by(STATUS_RANK, tasks.c.position, tasks.c.number)
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [to_card(row) for row in rows[:limit]], len(rows) > limit


def to_card(row: RowMapping) -> BoardCard:
    """The row's task columns, with its two assignee columns grouped into an `Assignee`."""
    fields = dict(row)
    assignee_id, assignee_name = fields.pop("assignee_id"), fields.pop("assignee_name")
    assignee = Assignee(assignee_id, assignee_name) if assignee_id is not None else None
    return BoardCard(**fields, assignee=assignee)
