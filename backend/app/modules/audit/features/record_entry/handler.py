import uuid
from dataclasses import dataclass
from typing import Any

from app.modules.audit.domain.audit_entry import AuditEntry
from app.modules.audit.features.record_entry.unit_of_work import RecordEntryUnitOfWork


@dataclass(frozen=True)
class RecordEntry:
    org_id: uuid.UUID
    actor_id: uuid.UUID
    action: str
    entity_type: str
    entity_id: uuid.UUID
    changes: dict[str, Any]


class RecordEntryHandler:
    def __init__(self, uow: RecordEntryUnitOfWork) -> None:
        self._uow = uow

    async def handle(self, cmd: RecordEntry) -> None:
        await self._uow.entries.add(
            AuditEntry(
                cmd.org_id, cmd.actor_id, cmd.action, cmd.entity_type, cmd.entity_id, cmd.changes
            )
        )
