from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.domain.audit_entry import AuditEntry


class SqlAuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, entry: AuditEntry) -> None:
        self._session.add(entry)
