import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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

    async def get_by_number(self, project_id: uuid.UUID, number: int) -> Task | None:
        stmt = select(Task).where(tasks.c.project_id == project_id, tasks.c.number == number)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_for_project(self, project_id: uuid.UUID) -> list[Task]:
        stmt = select(Task).where(tasks.c.project_id == project_id).order_by(tasks.c.number.desc())
        return list((await self._session.execute(stmt)).scalars())
