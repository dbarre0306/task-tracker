import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksMoveRequest(RpcRequest):
    """Put the task in the `status` column at `position` (0 is the top; past the bottom means
    the bottom). Done and cancelled ignore `position`: they show the latest finished first."""

    task_id: uuid.UUID
    status: TaskStatus
    position: int = Field(ge=0, le=100_000, description="Where in the column, 0 at the top.")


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
    position: int | None = Field(description="0 at the top; null when done or cancelled.")
    version: int


class TasksMoveResponse(OkResponse):
    task: TaskOut
