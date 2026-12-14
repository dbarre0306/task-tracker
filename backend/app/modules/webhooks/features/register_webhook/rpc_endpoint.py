from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.modules.webhooks.features.register_webhook import handler
from app.modules.webhooks.features.register_webhook.schemas import (
    WebhookOut,
    WebhooksRegisterRequest,
    WebhooksRegisterResponse,
)
from app.modules.webhooks.features.register_webhook.unit_of_work import (
    RegisterWebhookUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "webhooks.register", response_model=WebhooksRegisterResponse)
async def webhooks_register(
    body: WebhooksRegisterRequest,
    uow: RegisterWebhookUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    settings: Settings = Depends(get_settings),
) -> WebhooksRegisterResponse:
    cmd = handler.RegisterWebhook(
        body.team_id,
        body.url,
        tuple(body.events),
        tuple(settings.webhook_allowed_hosts),
    )
    hook = await handler.handle(cmd, actor, uow)
    return WebhooksRegisterResponse(
        webhook=WebhookOut.model_validate(hook, from_attributes=True), secret=hook.secret
    )
