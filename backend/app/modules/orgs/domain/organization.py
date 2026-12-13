import uuid
from datetime import datetime


class Organization:
    def __init__(
        self,
        name: str,
        slug: str,
        workspace_id: uuid.UUID,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.name = name
        self.slug = slug
        self.workspace_id = workspace_id
        self.created_at = created_at
        self.updated_at = updated_at
