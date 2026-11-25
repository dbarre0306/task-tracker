import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.domain.audit_entry import AuditEntry
from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_organization, insert_user

pytestmark = pytest.mark.db


async def test_record_inserts_row_with_fields(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    changes = {"after": {"name": "Acme", "slug": "acme"}}
    await record_entry(
        UnitOfWork(db_session),
        org_id=org.id,
        actor_id=user.id,
        action="org.created",
        entity_type="organization",
        entity_id=org.id,
        changes=changes,
    )

    entry = (await db_session.execute(select(AuditEntry))).scalar_one()
    assert (entry.org_id, entry.actor_id, entry.entity_id) == (org.id, user.id, org.id)
    assert (entry.action, entry.entity_type) == ("org.created", "organization")
    assert entry.changes == changes


async def test_record_does_not_commit(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    await record_entry(
        UnitOfWork(db_session),
        org_id=org.id,
        actor_id=user.id,
        action="org.created",
        entity_type="organization",
        entity_id=org.id,
        changes={},
    )

    await db_session.rollback()

    count = (await db_session.execute(select(func.count()).select_from(AuditEntry))).scalar_one()
    assert count == 0
