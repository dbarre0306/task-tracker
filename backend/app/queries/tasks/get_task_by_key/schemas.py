import uuid
from datetime import date

from pydantic import BaseModel

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksGetByKeyRequest(RpcRequest):
    """The org and the task's `key` (such as `API-7`), bound from the query string.

    The key is not format-checked: one nobody could have created is simply not found.
    """

    org_id: uuid.UUID
    key: str


class AssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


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


class TasksGetByKeyResponse(OkResponse):
    task: TaskDetailOut
