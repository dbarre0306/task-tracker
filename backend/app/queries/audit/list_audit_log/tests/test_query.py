import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.domain.audit_entry import AuditEntry
from app.persistence.keyset import encode_cursor
from app.queries.audit.list_audit_log.model import AuditFilter, EntityType
from app.queries.audit.list_audit_log.query import SqlAuditLogQuery
from app.shared.domain.errors import DomainValidationError
from tests.helpers.db import insert_organization, insert_user

pytestmark = pytest.mark.db

T0 = datetime(2026, 12, 13, 9, 0, tzinfo=UTC)
ONE_VALUE = encode_cursor(["x"])
BAD_DATE = encode_cursor(["not-a-date", str(uuid.UUID(int=1))])


async def _entry(
    session: AsyncSession,
    org_id: uuid.UUID,
    actor_id: uuid.UUID,
    minutes: int = 0,
    entity_type: str = "task",
    changes: dict[str, object] | None = None,
) -> uuid.UUID:
    entry = AuditEntry(
        org_id,
        actor_id,
        f"{entity_type}.updated",
        entity_type,
        uuid.uuid4(),
        changes or {},
        created_at=T0 + timedelta(minutes=minutes),
    )
    session.add(entry)
    await session.flush()
    return entry.id


async def test_lists_the_orgs_entries_newest_first_with_their_actor(
    db_session: AsyncSession,
) -> None:
    ada = await insert_user(db_session, full_name="Ada")
    org = await insert_organization(db_session)
    other = await insert_organization(db_session)
    changes: dict[str, object] = {
        "key": "API-1",
        "before": {"title": "Old"},
        "after": {"title": "New"},
    }
    old = await _entry(db_session, org.id, ada.id, 1)
    new = await _entry(db_session, org.id, ada.id, 2, changes=changes)
    await _entry(db_session, other.id, ada.id, 3)

    items, next_cursor = await SqlAuditLogQuery(db_session).page(
        AuditFilter(org.id), limit=25, cursor=None
    )

    assert [i.id for i in items] == [new, old]
    assert next_cursor == ""
    first = items[0]
    assert (first.action, first.entity_type, first.changes) == ("task.updated", "task", changes)
    assert (first.actor.id, first.actor.full_name) == (ada.id, "Ada")
    assert first.created_at == T0 + timedelta(minutes=2)


async def test_filters_by_entity_type_and_actor(db_session: AsyncSession) -> None:
    ada = await insert_user(db_session)
    bob = await insert_user(db_session)
    org = await insert_organization(db_session)
    ada_task = await _entry(db_session, org.id, ada.id, 1, "task")
    await _entry(db_session, org.id, ada.id, 2, "tag")
    bob_task = await _entry(db_session, org.id, bob.id, 3, "task")
    query = SqlAuditLogQuery(db_session)

    async def ids(where: AuditFilter) -> list[uuid.UUID]:
        items, _ = await query.page(where, limit=25, cursor=None)
        return [i.id for i in items]

    assert await ids(AuditFilter(org.id, EntityType.TASK)) == [bob_task, ada_task]
    assert await ids(AuditFilter(org.id, EntityType.TASK, ada.id)) == [ada_task]
    assert await ids(AuditFilter(org.id, EntityType.WEBHOOK)) == []


async def test_pages_follow_without_gaps_or_repeats_across_equal_times(
    db_session: AsyncSession,
) -> None:
    ada = await insert_user(db_session)
    org = await insert_organization(db_session)
    ids = {await _entry(db_session, org.id, ada.id) for _ in range(5)}  # all the same time
    query = SqlAuditLogQuery(db_session)

    seen: list[uuid.UUID] = []
    cursor: str | None = None
    for _ in range(5):
        items, next_cursor = await query.page(AuditFilter(org.id), limit=2, cursor=cursor)
        seen += [i.id for i in items]
        if not next_cursor:
            break
        cursor = next_cursor

    assert len(seen) == 5
    assert set(seen) == ids


@pytest.mark.parametrize("cursor", ["garbage", ONE_VALUE, BAD_DATE])
async def test_an_invalid_cursor_is_refused(db_session: AsyncSession, cursor: str) -> None:
    org = await insert_organization(db_session)

    with pytest.raises(DomainValidationError) as caught:
        await SqlAuditLogQuery(db_session).page(AuditFilter(org.id), limit=25, cursor=cursor)

    assert caught.value.code == "invalid_cursor"
