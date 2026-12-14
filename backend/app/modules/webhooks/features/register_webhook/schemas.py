import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.modules.webhooks.domain.events import WebhookEvent
from app.shared.http.rpc import OkResponse, RpcRequest

WebhookUrl = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2048)]


class WebhooksRegisterRequest(RpcRequest):
    """The team, the URL to POST to and the events to send (at least one)."""

    team_id: uuid.UUID
    url: WebhookUrl
    events: list[WebhookEvent] = Field(min_length=1, max_length=len(WebhookEvent) * 2)


class WebhookOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    url: str
    events: list[WebhookEvent]
    is_active: bool
    disabled_at: datetime | None
    disabled_reason: str | None
    created_at: datetime


class WebhooksRegisterResponse(OkResponse):
    webhook: WebhookOut
    secret: str
    """The key that signs every delivery (`X-Signature`). Shown only here, once."""
