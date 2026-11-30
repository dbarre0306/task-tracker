import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = pytest.mark.db


async def _deliveries(session: AsyncSession) -> list[WebhookDelivery]:
    return list((await session.execute(select(WebhookDelivery))).scalars())


async def test_enqueues_for_each_subscribed_active_webhook(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    first = await insert_webhook(db_session, org.id, ["task.created", "task.updated"])
    second = await insert_webhook(db_session, org.id, ["task.created"])

    await enqueue(UnitOfWork(db_session), org_id=org.id, event="task.created", payload={"id": "1"})

    rows = await _deliveries(db_session)
    assert {d.webhook_id for d in rows} == {first.id, second.id}
    for row in rows:
        assert (row.event, row.payload) == ("task.created", {"id": "1"})
        assert (row.status, row.attempts) == (DeliveryStatus.PENDING, 0)


async def test_next_attempt_is_the_database_now(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    await insert_webhook(db_session, org.id, ["task.created"])

    await enqueue(UnitOfWork(db_session), org_id=org.id, event="task.created", payload={})
    await db_session.flush()

    (row,) = await _deliveries(db_session)
    await db_session.refresh(row)
    now = (await db_session.execute(select(func.now()))).scalar_one()
    assert row.next_attempt_at is not None and row.next_attempt_at <= now


async def test_skips_inactive_webhooks(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    await insert_webhook(db_session, org.id, ["task.created"], is_active=False)

    await enqueue(UnitOfWork(db_session), org_id=org.id, event="task.created", payload={})

    assert await _deliveries(db_session) == []


async def test_skips_webhooks_not_subscribed_to_the_event(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    await insert_webhook(db_session, org.id, ["task.updated"])

    await enqueue(UnitOfWork(db_session), org_id=org.id, event="task.created", payload={})

    assert await _deliveries(db_session) == []


async def test_skips_webhooks_of_other_orgs(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    other = await insert_organization(db_session)
    await insert_webhook(db_session, other.id, ["task.created"])

    await enqueue(UnitOfWork(db_session), org_id=org.id, event="task.created", payload={})

    assert await _deliveries(db_session) == []


async def test_no_webhooks_is_a_no_op(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)

    await enqueue(UnitOfWork(db_session), org_id=org.id, event="task.created", payload={})

    assert await _deliveries(db_session) == []
