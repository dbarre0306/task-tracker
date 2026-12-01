import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Task
from app.modules.tasks.persistence.tables import tasks
from app.persistence.keyset import encode_cursor, parse_cursor
from app.shared.domain.errors import DomainValidationError

MAX_TASK_NUMBER = 2**31 - 1  # `tasks.number` is a 32-bit integer


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, task: Task) -> None:
        self._session.add(task)
        await self._session.flush()

    async def get(self, task_id: uuid.UUID) -> Task | None:
        stmt = select(Task).where(tasks.c.id == task_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_by_number(self, project_id: uuid.UUID, number: int) -> Task | None:
        stmt = select(Task).where(tasks.c.project_id == project_id, tasks.c.number == number)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Task], str]:
        # Numbers are unique within a project, so the number alone is a total order.
        stmt = (
            select(Task)
            .where(tasks.c.project_id == project_id)
            .order_by(tasks.c.number.desc())
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(tasks.c.number < parse_number_cursor(cursor))
        rows = list((await self._session.scalars(stmt)).all())
        page = rows[:limit]
        if len(rows) <= limit:
            return page, ""
        return page, encode_cursor([str(page[-1].number)])


def parse_number_cursor(cursor: str) -> int:
    """The task number a cursor stands for; a number no task could have is an invalid cursor."""
    (number,) = parse_cursor(cursor, int)
    if not 1 <= number <= MAX_TASK_NUMBER:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.")
    return int(number)
