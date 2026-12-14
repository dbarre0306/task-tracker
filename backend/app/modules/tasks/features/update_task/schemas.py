import uuid
from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

TaskTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200), Polite
]


class TasksUpdateRequest(RpcRequest):
    """Only the fields sent are changed. `assignee_id` and `due_date` may be null to clear them;
    the other fields may be left out but not null."""

    task_id: uuid.UUID
    version: int = Field(ge=1, description="The version of the task the edit is based on.")
    title: TaskTitle | None = None
    description: str | None = None
    status: TaskStatus | None = None
    priority: Priority | None = None
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None

    @field_validator("title", "description", "status", "priority", mode="before")
    @classmethod
    def not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Leave the field out to keep it; it cannot be null.")
        return value


class TaskOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    number: int
    key: str
    title: str
    description: str
    status: TaskStatus
    priority: Priority
    reporter_id: uuid.UUID
    assignee_id: uuid.UUID | None
    due_date: date | None
    version: int


class TasksUpdateResponse(OkResponse):
    task: TaskOut
