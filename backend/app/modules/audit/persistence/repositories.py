from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.domain.audit_entry import AuditEntry


class SqlAuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, entry: AuditEntry) -> None:
        self._session.add(entry)
        await self._session.flush()
