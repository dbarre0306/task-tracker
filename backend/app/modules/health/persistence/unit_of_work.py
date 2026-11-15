from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.session import get_session
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class HealthSqlUnitOfWork(BaseSqlUnitOfWork):
    async def ping(self) -> None:
        """SELECT 1 — used by the readiness probe."""
        await self.session.execute(text("SELECT 1"))


def get_uow(session: AsyncSession = Depends(get_session)) -> HealthSqlUnitOfWork:
    return HealthSqlUnitOfWork(session)
