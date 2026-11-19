import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.api.protocol import AuditApi
from app.modules.audit.features.record_entry.handler import RecordEntry, RecordEntryHandler
from app.modules.audit.persistence.unit_of_work import AuditSqlUnitOfWork
from app.persistence.session import SessionDep


class SqlAuditApi:
    """Thin facade over the audit use cases, running them in the request's session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        uow = AuditSqlUnitOfWork(session)
        self._record_entry = RecordEntryHandler(uow)

    async def record(
        self,
        *,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID,
        changes: dict[str, Any],
    ) -> None:
        await self._record_entry.handle(
            RecordEntry(org_id, actor_id, action, entity_type, entity_id, changes)
        )
        await self._session.flush()


def get_audit_api(session: SessionDep) -> AuditApi:
    return SqlAuditApi(session)
