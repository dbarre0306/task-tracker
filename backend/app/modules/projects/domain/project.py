import uuid
from datetime import datetime


class Project:
    def __init__(
        self,
        team_id: uuid.UUID,
        key: str,
        name: str,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.team_id = team_id
        self.key = key
        self.name = name
        self.next_task_number = 1
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at: datetime | None = None

    def allocate_task_number(self) -> int:
        """Hand out the number for the project's next task, then move on to the one after."""
        number = self.next_task_number
        self.next_task_number += 1
        return number
