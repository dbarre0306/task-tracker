import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Task
from app.modules.tasks.persistence.tables import tasks


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def next_number(self, project_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(tasks.c.number), 0)).where(
            tasks.c.project_id == project_id
        )
        highest: int = (await self._session.execute(stmt)).scalar_one()
        return highest + 1

    async def add(self, task: Task) -> None:
        self._session.add(task)
        await self._session.flush()
