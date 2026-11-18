import uuid

from app.modules.audit.domain.audit_entry import AuditEntry


def test_audit_entry_keeps_its_fields_and_changes() -> None:
    org_id, actor_id, entity_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    changes = {"after": {"name": "Acme"}}

    entry = AuditEntry(org_id, actor_id, "org.created", "organization", entity_id, changes)

    assert isinstance(entry.id, uuid.UUID)
    assert (entry.org_id, entry.actor_id, entry.entity_id) == (org_id, actor_id, entity_id)
    assert (entry.action, entry.entity_type) == ("org.created", "organization")
    assert entry.changes == changes
