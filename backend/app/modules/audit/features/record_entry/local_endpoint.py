import uuid
from typing import Any

from app.modules.audit.features.record_entry.handler import RecordEntry, RecordEntryHandler
from app.modules.audit.features.record_entry.unit_of_work import RecordEntryUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def record_entry(
    uow: UnitOfWork,
    *,
    org_id: uuid.UUID,
    actor_id: uuid.UUID,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID,
    changes: dict[str, Any],
) -> None:
    """Add an audit entry in the caller's transaction; flushes, never commits."""
    await RecordEntryHandler(uow.derive(RecordEntryUnitOfWork)).handle(
        RecordEntry(org_id, actor_id, action, entity_type, entity_id, changes)
    )
    await uow.flush()
