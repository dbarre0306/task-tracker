import uuid
from datetime import datetime


class Comment:
    """A remark someone left on a task. It belongs to the task's org through the task; hidden
    rather than removed when deleted, like tasks."""

    def __init__(
        self,
        task_id: uuid.UUID,
        author_id: uuid.UUID,
        body: str,
        created_at: datetime | None = None,
        id: uuid.UUID | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.task_id = task_id
        self.author_id = author_id
        self.body = body
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at: datetime | None = None
