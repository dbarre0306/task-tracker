from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class SqlHealthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def ping(self) -> None:
        """SELECT 1 — used by the readiness probe."""
        await self._session.execute(text("SELECT 1"))
