from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.webhooks.list_webhooks import handler
from app.queries.webhooks.list_webhooks.schemas import (
    WebhookListItemOut,
    WebhooksListRequest,
    WebhooksListResponse,
)
from app.queries.webhooks.list_webhooks.unit_of_work import ListWebhooksUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "webhooks.list", response_model=WebhooksListResponse)
async def webhooks_list(
    params: Annotated[WebhooksListRequest, Query()],
    uow: ListWebhooksUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> WebhooksListResponse:
    page = await handler.handle(handler.ListWebhooks(params.team_id, params.limit), actor, uow)
    return WebhooksListResponse(
        webhooks=[
            WebhookListItemOut.model_validate(h, from_attributes=True) for h in page.webhooks
        ],
        has_more=page.has_more,
    )
