import uuid
from dataclasses import dataclass

from app.queries.webhooks.list_deliveries.model import DeliveryItem
from app.queries.webhooks.list_deliveries.unit_of_work import ListDeliveriesUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListDeliveries:
    webhook_id: uuid.UUID
    cursor: str
    limit: int


@dataclass(frozen=True)
class DeliveryPage:
    deliveries: list[DeliveryItem]
    next_cursor: str


async def handle(cmd: ListDeliveries, actor: Actor, uow: ListDeliveriesUnitOfWork) -> DeliveryPage:
    """One page of the webhook's delivery log, newest first; only owners may read it.

    A deleted webhook's log is still readable. An unknown webhook and one in an org the actor
    is not in give the same `NotFound`, so ids don't leak existence.
    """
    org_id = await uow.deliveries.webhook_org(cmd.webhook_id)
    if org_id is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.ORG_MANAGE, org_id=org_id)
    deliveries, next_cursor = await uow.deliveries.list_for_webhook(
        cmd.webhook_id, limit=cmd.limit, cursor=cmd.cursor or None
    )
    return DeliveryPage(deliveries, next_cursor)
