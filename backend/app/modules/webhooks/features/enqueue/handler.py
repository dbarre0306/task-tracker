import uuid
from dataclasses import dataclass
from typing import Any

from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery
from app.modules.webhooks.features.enqueue.unit_of_work import EnqueueUnitOfWork


@dataclass(frozen=True)
class Enqueue:
    team_id: uuid.UUID
    event: str
    payload: dict[str, Any]


async def handle(cmd: Enqueue, uow: EnqueueUnitOfWork) -> None:
    """One pending delivery per active webhook in the team subscribed to the event."""
    for hook in await uow.webhooks.active_for_event(cmd.team_id, cmd.event):
        # next_attempt_at stays unset so the database's now() makes it due immediately.
        await uow.deliveries.add(
            WebhookDelivery(webhook_id=hook.id, event=cmd.event, payload=cmd.payload)
        )
