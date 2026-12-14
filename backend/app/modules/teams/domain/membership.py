import uuid
from datetime import datetime

from app.shared.domain.permissions import Role

DEFAULT_WIP_LIMIT = 3
MIN_WIP_LIMIT = 1
MAX_WIP_LIMIT = 99
"""A member's WIP limit, when they have one, is within these bounds (checked by the table too)."""


class Membership:
    def __init__(
        self,
        user_id: uuid.UUID,
        team_id: uuid.UUID,
        role: Role,
        wip_limit: int | None = DEFAULT_WIP_LIMIT,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.user_id = user_id
        self.team_id = team_id
        self.role = role
        # The most tasks the member may have in progress in the team at once; None means no limit.
        self.wip_limit = wip_limit
        self.created_at = created_at
        self.updated_at = updated_at
