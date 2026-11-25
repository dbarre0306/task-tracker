from typing import Protocol

from app.modules.audit.domain.audit_entry import AuditEntry


class AuditRepository(Protocol):
    def add(self, entry: AuditEntry) -> None: ...
