from sqlalchemy import text

from app.persistence.session import SessionDep
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class HealthSqlUnitOfWork(BaseSqlUnitOfWork):
    async def ping(self) -> None:
        """SELECT 1 — used by the readiness probe."""
        await self.session.execute(text("SELECT 1"))


def get_uow(session: SessionDep) -> HealthSqlUnitOfWork:
    return HealthSqlUnitOfWork(session)
