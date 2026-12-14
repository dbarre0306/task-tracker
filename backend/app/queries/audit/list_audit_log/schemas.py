import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.queries.audit.list_audit_log.model import EntityType
from app.shared.http.pagination import PagedRequest, ResponseMetadata
from app.shared.http.rpc import OkResponse


class AuditListRequest(PagedRequest):
    """The team, optional `entity_type` and `actor_id` filters, `cursor`, and `limit` (1-100,
    default 25)."""

    team_id: uuid.UUID
    entity_type: EntityType | None = None
    actor_id: uuid.UUID | None = None


class AuditActorOut(BaseModel):
    id: uuid.UUID
    full_name: str


class AuditEntryOut(BaseModel):
    id: uuid.UUID
    action: str
    """What happened, e.g. `task.updated` or `team.member_role_changed`."""
    entity_type: str
    entity_id: uuid.UUID
    actor: AuditActorOut
    """Who did it, still named after they leave the team."""
    changes: dict[str, Any]
    """What changed: `before` and/or `after` objects of the changed fields, plus what names the
    thing (a task's `key`, a membership's `user_id`)."""
    created_at: datetime


class AuditListResponse(OkResponse):
    entries: list[AuditEntryOut]
    response_metadata: ResponseMetadata
