from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.webhooks.features.delete_webhook import handler
from app.modules.webhooks.features.delete_webhook.schemas import (
    WebhooksDeleteRequest,
    WebhooksDeleteResponse,
)
from app.modules.webhooks.features.delete_webhook.unit_of_work import (
    DeleteWebhookUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "webhooks.delete", response_model=WebhooksDeleteResponse)
async def webhooks_delete(
    body: WebhooksDeleteRequest,
    uow: DeleteWebhookUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    deleted_at: datetime = Depends(now),
) -> WebhooksDeleteResponse:
    await handler.handle(handler.DeleteWebhook(body.webhook_id, deleted_at), actor, uow)
    return WebhooksDeleteResponse()
