import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.webhooks.domain.events import WebhookEvent
from app.shared.http.rpc import OkResponse, RpcRequest


class WebhooksListRequest(RpcRequest):
    """The team and `limit` (1-200, default 50). A team has few webhooks: there is no cursor."""

    team_id: uuid.UUID
    limit: int = Field(default=50, ge=1, le=200)


class WebhookListItemOut(BaseModel):
    id: uuid.UUID
    url: str
    events: list[WebhookEvent]
    is_active: bool
    disabled_at: datetime | None
    """When the worker turned the webhook off after too many failed deliveries in a row."""
    disabled_reason: str | None
    consecutive_failures: int
    """Deliveries in a row that failed after all their retries; 0 after any success."""
    created_at: datetime


class WebhooksListResponse(OkResponse):
    webhooks: list[WebhookListItemOut]
    has_more: bool
