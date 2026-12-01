import uuid
from datetime import datetime


class Project:
    def __init__(
        self,
        org_id: uuid.UUID,
        key: str,
        name: str,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.org_id = org_id
        self.key = key
        self.name = name
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at: datetime | None = None
