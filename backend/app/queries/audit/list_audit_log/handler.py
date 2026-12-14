import uuid
from dataclasses import dataclass

from app.queries.audit.list_audit_log.model import AuditFilter, AuditItem, EntityType
from app.queries.audit.list_audit_log.unit_of_work import ListAuditLogUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListAuditLog:
    team_id: uuid.UUID
    entity_type: EntityType | None
    actor_id: uuid.UUID | None
    cursor: str
    limit: int


@dataclass(frozen=True)
class AuditPage:
    entries: list[AuditItem]
    next_cursor: str


async def handle(cmd: ListAuditLog, actor: Actor, uow: ListAuditLogUnitOfWork) -> AuditPage:
    """One page of the team's audit log, newest first, optionally only one kind of thing or one
    actor's entries; only owners may read it."""
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    where = AuditFilter(cmd.team_id, cmd.entity_type, cmd.actor_id)
    entries, next_cursor = await uow.entries.page(where, limit=cmd.limit, cursor=cmd.cursor or None)
    return AuditPage(entries, next_cursor)
