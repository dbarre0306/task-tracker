import uuid
from datetime import date

from pydantic import BaseModel

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksGetRequest(RpcRequest):
    """The task's `task_id`, bound from the query string."""

    task_id: uuid.UUID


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


class TasksGetResponse(OkResponse):
    task: TaskOut
