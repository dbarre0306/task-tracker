import uuid

from app.modules.audit.domain.audit_entry import AuditEntry
from app.modules.audit.features.record_entry.handler import RecordEntry, RecordEntryHandler


class FakeEntries:
    def __init__(self) -> None:
        self.added: list[AuditEntry] = []

    def add(self, entry: AuditEntry) -> None:
        self.added.append(entry)


class FakeUoW:
    def __init__(self) -> None:
        self.entries = FakeEntries()


async def test_adds_one_entry_with_the_command_fields() -> None:
    org_id, actor_id, entity_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    changes = {"after": {"name": "Acme"}}
    uow = FakeUoW()

    await RecordEntryHandler(uow).handle(
        RecordEntry(org_id, actor_id, "org.created", "organization", entity_id, changes)
    )

    (entry,) = uow.entries.added
    assert (entry.org_id, entry.actor_id, entry.entity_id) == (org_id, actor_id, entity_id)
    assert (entry.action, entry.entity_type) == ("org.created", "organization")
    assert entry.changes == changes
