import uuid
from datetime import date
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

TaskTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200), Polite
]


class TasksCreateRequest(RpcRequest):
    project_id: uuid.UUID
    title: TaskTitle
    description: str = ""
    priority: Priority = Priority.MEDIUM
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None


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


class TasksCreateResponse(OkResponse):
    task: TaskOut
