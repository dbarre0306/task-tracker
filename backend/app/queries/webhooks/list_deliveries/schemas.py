import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus
from app.shared.http.pagination import PagedRequest, ResponseMetadata
from app.shared.http.rpc import OkResponse


class WebhooksDeliveriesRequest(PagedRequest):
    """The webhook, `cursor`, and `limit` (1-100, default 20)."""

    webhook_id: uuid.UUID
    limit: int = Field(default=20, ge=1, le=100)


class DeliveryOut(BaseModel):
    id: uuid.UUID
    event: str
    status: DeliveryStatus
    attempts: int
    """Attempts made so far: 3 (one plus two retries) for a delivery that failed for good."""
    next_attempt_at: datetime
    """When it is (or was) next due; while in flight, when the worker's claim runs out."""
    last_error: str | None
    created_at: datetime
    updated_at: datetime


class WebhooksDeliveriesResponse(OkResponse):
    deliveries: list[DeliveryOut]
    response_metadata: ResponseMetadata
