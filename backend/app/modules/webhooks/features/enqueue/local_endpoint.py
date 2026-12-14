import uuid
from typing import Any

from app.modules.webhooks.features.enqueue.handler import Enqueue, handle
from app.modules.webhooks.features.enqueue.unit_of_work import EnqueueUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def enqueue(
    uow: UnitOfWork, *, team_id: uuid.UUID, event: str, payload: dict[str, Any]
) -> None:
    """Queue deliveries of an event in the caller's transaction."""
    await handle(Enqueue(team_id, event, payload), uow.derive(EnqueueUnitOfWork))
