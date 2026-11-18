import uuid
from datetime import datetime

from app.shared.domain.permissions import Role


class Membership:
    def __init__(
        self,
        user_id: uuid.UUID,
        org_id: uuid.UUID,
        role: Role,
        wip_limit: int | None = 3,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.user_id = user_id
        self.org_id = org_id
        self.role = role
        self.wip_limit = wip_limit
        self.created_at = created_at
        self.updated_at = updated_at
