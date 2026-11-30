from typing import Protocol

from app.modules.audit.domain.audit_entry import AuditEntry


class AuditRepository(Protocol):
    async def add(self, entry: AuditEntry) -> None:
        """Persist the entry so rows that refer to it can follow."""
        ...
