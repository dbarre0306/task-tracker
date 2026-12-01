import uuid
from datetime import date, datetime
from enum import StrEnum


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Task:
    def __init__(
        self,
        project_id: uuid.UUID,
        project_key: str,
        number: int,
        title: str,
        reporter_id: uuid.UUID,
        status: TaskStatus = TaskStatus.TODO,
        priority: Priority = Priority.MEDIUM,
        description: str = "",
        assignee_id: uuid.UUID | None = None,
        due_date: date | None = None,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.project_id = project_id
        self.number = number
        self.key = f"{project_key}-{number}"
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id
        self.assignee_id = assignee_id
        self.due_date = due_date
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at: datetime | None = None
