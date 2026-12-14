"""Read side of a team's audit log, each entry joined to its actor.

`audit_log` and `users` have no `deleted_at`: entries are never hidden, and an actor who has
since left the team still has a name.
"""

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.persistence.tables import audit_log
from app.modules.users.persistence.tables import users
from app.persistence.keyset import after, encode_cursor, parse_cursor
from app.queries.audit.list_audit_log.model import AuditActor, AuditFilter, AuditItem
from app.shared.domain.errors import DomainValidationError


def _parse(cursor: str) -> tuple[datetime, uuid.UUID]:
    """The (created_at, id) the cursor points after, or `invalid_cursor`."""
    created_at, entry_id = parse_cursor(cursor, str, uuid.UUID)
    try:
        return datetime.fromisoformat(created_at), entry_id
    except ValueError as exc:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.") from exc


def _matching(where: AuditFilter) -> list[ColumnElement[bool]]:
    """The WHERE clauses for the team and whichever optional filters are set."""
    clauses = [audit_log.c.team_id == where.team_id]
    if where.entity_type is not None:
        clauses.append(audit_log.c.entity_type == where.entity_type.value)
    if where.actor_id is not None:
        clauses.append(audit_log.c.actor_id == where.actor_id)
    return clauses


class SqlAuditLogQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def page(
        self, where: AuditFilter, *, limit: int, cursor: str | None
    ) -> tuple[list[AuditItem], str]:
        a = audit_log
        stmt = (
            select(
                a.c.id,
                a.c.action,
                a.c.entity_type,
                a.c.entity_id,
                a.c.actor_id,
                users.c.full_name,
                a.c.changes,
                a.c.created_at,
            )
            .join(users, users.c.id == a.c.actor_id)
            .where(*_matching(where))
            .order_by(a.c.created_at.desc(), a.c.id.desc())
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(after([a.c.created_at, a.c.id], _parse(cursor), [True, True]))
        rows = (await self._session.execute(stmt)).all()
        page = [
            AuditItem(
                r.id,
                r.action,
                r.entity_type,
                r.entity_id,
                AuditActor(r.actor_id, r.full_name),
                r.changes,
                r.created_at,
            )
            for r in rows[:limit]
        ]
        if len(rows) <= limit:
            return page, ""
        last = page[-1]
        return page, encode_cursor([last.created_at.isoformat(), str(last.id)])
