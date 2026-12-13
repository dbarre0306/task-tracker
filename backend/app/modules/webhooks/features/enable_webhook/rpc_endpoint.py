from fastapi import APIRouter, Depends

from app.modules.webhooks.features.enable_webhook import handler
from app.modules.webhooks.features.enable_webhook.schemas import (
    WebhooksEnableRequest,
    WebhooksEnableResponse,
)
from app.modules.webhooks.features.enable_webhook.unit_of_work import (
    EnableWebhookUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "webhooks.enable", response_model=WebhooksEnableResponse)
async def webhooks_enable(
    body: WebhooksEnableRequest,
    uow: EnableWebhookUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> WebhooksEnableResponse:
    await handler.handle(handler.EnableWebhook(body.webhook_id), actor, uow)
    return WebhooksEnableResponse()
