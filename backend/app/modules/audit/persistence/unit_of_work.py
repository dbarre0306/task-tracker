from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.persistence.repositories import SqlAuditRepository
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class AuditSqlUnitOfWork(BaseSqlUnitOfWork):
    def __init__(self, session: AsyncSession):
        super().__init__(session)
        self.entries = SqlAuditRepository(session)
