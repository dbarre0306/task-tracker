import uuid
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest

TaskTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TasksCreateRequest(RpcRequest):
    project_id: uuid.UUID
    title: TaskTitle


class TaskOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    number: int
    title: str
    status: TaskStatus
    priority: Priority
    reporter_id: uuid.UUID


class TasksCreateResponse(OkResponse):
    task: TaskOut
