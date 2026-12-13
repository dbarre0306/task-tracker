from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.webhooks.list_deliveries import handler
from app.queries.webhooks.list_deliveries.schemas import (
    DeliveryOut,
    WebhooksDeliveriesRequest,
    WebhooksDeliveriesResponse,
)
from app.queries.webhooks.list_deliveries.unit_of_work import ListDeliveriesUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "webhooks.deliveries", response_model=WebhooksDeliveriesResponse)
async def webhooks_deliveries(
    params: Annotated[WebhooksDeliveriesRequest, Query()],
    uow: ListDeliveriesUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> WebhooksDeliveriesResponse:
    cmd = handler.ListDeliveries(params.webhook_id, params.cursor, params.limit)
    page = await handler.handle(cmd, actor, uow)
    return WebhooksDeliveriesResponse(
        deliveries=[DeliveryOut.model_validate(d, from_attributes=True) for d in page.deliveries],
        response_metadata=ResponseMetadata(next_cursor=page.next_cursor),
    )
