from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Task


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, task: Task) -> None:
        self._session.add(task)
        await self._session.flush()
