import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.queries.webhooks.list_webhooks.query import SqlWebhookListQuery
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = pytest.mark.db

T0 = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)


async def _hook(
    session: AsyncSession, org_id: uuid.UUID, minutes: int, **overrides: Any
) -> uuid.UUID:
    hook = await insert_webhook(
        session, org_id, ["task.created"], created_at=T0 + timedelta(minutes=minutes), **overrides
    )
    return hook.id


async def test_lists_the_orgs_live_webhooks_oldest_first(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    second = await _hook(db_session, org.id, 2)
    first = await _hook(db_session, org.id, 1)

    items, has_more = await SqlWebhookListQuery(db_session).list_for_org(org.id, limit=50)

    assert [i.id for i in items] == [first, second]
    assert has_more is False


async def test_items_carry_the_webhooks_state(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    hook_id = await _hook(
        db_session,
        org.id,
        0,
        is_active=False,
        disabled_at=T0,
        disabled_reason="3 deliveries in a row failed",
        consecutive_failures=3,
    )

    (item,), _ = await SqlWebhookListQuery(db_session).list_for_org(org.id, limit=50)

    assert item.id == hook_id
    assert (item.url, item.events) == ("https://example.test/hook", ["task.created"])
    assert (item.is_active, item.disabled_at, item.disabled_reason) == (
        False,
        T0,
        "3 deliveries in a row failed",
    )
    assert (item.consecutive_failures, item.created_at) == (3, T0)


async def test_deleted_webhooks_are_hidden(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    live = await _hook(db_session, org.id, 1)
    await _hook(db_session, org.id, 2, deleted_at=T0)

    items, _ = await SqlWebhookListQuery(db_session).list_for_org(org.id, limit=50)

    assert [i.id for i in items] == [live]


async def test_other_orgs_webhooks_are_not_listed(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    other = await insert_organization(db_session)
    await _hook(db_session, other.id, 1)

    items, has_more = await SqlWebhookListQuery(db_session).list_for_org(org.id, limit=50)

    assert (items, has_more) == ([], False)


async def test_limit_and_has_more(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    ids = [await _hook(db_session, org.id, m) for m in (1, 2, 3)]

    items, has_more = await SqlWebhookListQuery(db_session).list_for_org(org.id, limit=2)

    assert [i.id for i in items] == ids[:2]
    assert has_more is True
