import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from app.modules.tasks.domain.errors import TaskVersionConflict
from app.modules.tasks.domain.task import Task
from app.modules.tasks.persistence.tables import tasks


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, task: Task) -> None:
        self._session.add(task)
        await self._session.flush()

    async def get(self, task_id: uuid.UUID) -> Task | None:
        stmt = select(Task).where(tasks.c.id == task_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def save(self, task: Task) -> None:
        # The UPDATE matches the version that was read; zero rows means someone wrote in between.
        try:
            await self._session.flush()
        except StaleDataError as exc:
            raise TaskVersionConflict() from exc
