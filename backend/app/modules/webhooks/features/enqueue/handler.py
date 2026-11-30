import uuid
from dataclasses import dataclass
from typing import Any

from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery
from app.modules.webhooks.features.enqueue.unit_of_work import EnqueueUnitOfWork


@dataclass(frozen=True)
class Enqueue:
    org_id: uuid.UUID
    event: str
    payload: dict[str, Any]


class EnqueueHandler:
    def __init__(self, uow: EnqueueUnitOfWork) -> None:
        self._uow = uow

    async def handle(self, cmd: Enqueue) -> None:
        """One pending delivery per active webhook in the org subscribed to the event."""
        for hook in await self._uow.webhooks.active_for_event(cmd.org_id, cmd.event):
            # next_attempt_at stays unset so the database's now() makes it due immediately.
            await self._uow.deliveries.add(
                WebhookDelivery(webhook_id=hook.id, event=cmd.event, payload=cmd.payload)
            )
