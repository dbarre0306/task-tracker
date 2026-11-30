import uuid
from typing import Any

from app.modules.webhooks.features.enqueue.handler import Enqueue, EnqueueHandler
from app.modules.webhooks.features.enqueue.unit_of_work import EnqueueUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def enqueue(
    uow: UnitOfWork, *, org_id: uuid.UUID, event: str, payload: dict[str, Any]
) -> None:
    """Queue deliveries of an event in the caller's transaction; flushes, never commits."""
    await EnqueueHandler(uow.derive(EnqueueUnitOfWork)).handle(Enqueue(org_id, event, payload))
    await uow.flush()
