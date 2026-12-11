import uuid
from datetime import date

from pydantic import BaseModel

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksGetRequest(RpcRequest):
    """The task's `task_id`, bound from the query string."""

    task_id: uuid.UUID


class AssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


class TaskTagOut(BaseModel):
    id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool


class TaskDetailOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    number: int
    key: str
    title: str
    description: str
    status: TaskStatus
    priority: Priority
    reporter_id: uuid.UUID
    assignee: AssigneeOut | None
    due_date: date | None
    version: int
    tags: list[TaskTagOut]


class TasksGetResponse(OkResponse):
    task: TaskDetailOut
