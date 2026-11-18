from typing import Protocol

from app.modules.audit.domain.audit_entry import AuditEntry


class EntriesPort(Protocol):
    def add(self, entry: AuditEntry) -> None: ...


class RecordEntryUoW(Protocol):
    @property
    def entries(self) -> EntriesPort: ...
