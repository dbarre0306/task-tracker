import uuid
from datetime import datetime
from typing import Any


class AuditEntry:
    def __init__(
        self,
        team_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID,
        changes: dict[str, Any],
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.team_id = team_id
        self.actor_id = actor_id
        self.action = action
        self.entity_type = entity_type
        self.entity_id = entity_id
        self.changes = changes
        self.created_at = created_at
