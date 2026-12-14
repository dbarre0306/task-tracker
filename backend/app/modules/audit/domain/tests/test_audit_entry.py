import uuid

from app.modules.audit.domain.audit_entry import AuditEntry


def test_audit_entry_keeps_its_fields_and_changes() -> None:
    team_id, actor_id, entity_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    changes = {"after": {"name": "Acme"}}

    entry = AuditEntry(team_id, actor_id, "team.created", "team", entity_id, changes)

    assert isinstance(entry.id, uuid.UUID)
    assert (entry.team_id, entry.actor_id, entry.entity_id) == (team_id, actor_id, entity_id)
    assert (entry.action, entry.entity_type) == ("team.created", "team")
    assert entry.changes == changes
