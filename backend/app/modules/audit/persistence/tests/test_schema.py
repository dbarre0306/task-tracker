import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.domain.audit_entry import AuditEntry
from tests.helpers.db import insert_team, insert_user

pytestmark = pytest.mark.db


async def test_audit_entry_round_trips_json_changes(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)
    changes = {"after": {"name": "Acme", "tags": ["a", "b"]}, "before": None}
    entry = AuditEntry(team.id, user.id, "team.created", "team", team.id, changes)
    db_session.add(entry)
    await db_session.flush()
    db_session.expunge(entry)

    stored = (await db_session.execute(select(AuditEntry))).scalar_one()

    assert stored.id == entry.id
    assert stored.changes == changes
    assert stored.created_at is not None
