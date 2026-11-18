import uuid
from datetime import datetime


class Webhook:
    def __init__(
        self,
        org_id: uuid.UUID,
        url: str,
        secret: str,
        events: list[str],
        is_active: bool = True,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.org_id = org_id
        self.url = url
        self.secret = secret
        self.events = events
        self.is_active = is_active
        self.created_at = created_at
        self.updated_at = updated_at
