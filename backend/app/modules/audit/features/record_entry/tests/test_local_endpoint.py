import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.domain.audit_entry import AuditEntry
from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_team, insert_user

pytestmark = pytest.mark.db


async def test_record_inserts_row_with_fields(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)
    changes = {"after": {"name": "Acme", "slug": "acme"}}
    await record_entry(
        UnitOfWork(db_session),
        team_id=team.id,
        actor_id=user.id,
        action="team.created",
        entity_type="team",
        entity_id=team.id,
        changes=changes,
    )

    entry = (await db_session.execute(select(AuditEntry))).scalar_one()
    assert (entry.team_id, entry.actor_id, entry.entity_id) == (team.id, user.id, team.id)
    assert (entry.action, entry.entity_type) == ("team.created", "team")
    assert entry.changes == changes


async def test_record_does_not_commit(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)
    await record_entry(
        UnitOfWork(db_session),
        team_id=team.id,
        actor_id=user.id,
        action="team.created",
        entity_type="team",
        entity_id=team.id,
        changes={},
    )

    await db_session.rollback()

    count = (await db_session.execute(select(func.count()).select_from(AuditEntry))).scalar_one()
    assert count == 0
