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

    A deleted webhook's log is still readable. An unknown webhook and one in a team the actor
    is not in give the same `NotFound`, so ids don't leak existence.
    """
    team_id = await uow.deliveries.webhook_team(cmd.webhook_id)
    if team_id is None:
        raise NotFound("team")
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=team_id)
    deliveries, next_cursor = await uow.deliveries.list_for_webhook(
        cmd.webhook_id, limit=cmd.limit, cursor=cmd.cursor or None
    )
    return DeliveryPage(deliveries, next_cursor)
