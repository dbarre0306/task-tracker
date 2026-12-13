"""What the worker reads when it claims deliveries to send."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class DueDelivery:
    """A delivery that is due (or whose lease ran out), locked for this worker, with what it
    needs to know about its webhook."""

    id: uuid.UUID
    webhook_id: uuid.UUID
    event: str
    payload: dict[str, Any]
    created_at: datetime
    url: str
    secret: str
    webhook_active: bool
    webhook_deleted: bool


@dataclass(frozen=True)
class Claimed:
    """A delivery this worker owns until `lease_until`: send it, then record the result."""

    id: uuid.UUID
    webhook_id: uuid.UUID
    event: str
    payload: dict[str, Any]
    created_at: datetime
    url: str
    secret: str
    lease_until: datetime
    """The claim's deadline; a result recorded after another worker reclaimed it is dropped."""


@dataclass(frozen=True)
class SendResult:
    """What happened to one attempt; `lease_until` lets the recorder drop a stale result."""

    delivery_id: uuid.UUID
    lease_until: datetime
    ok: bool
    error: str | None
