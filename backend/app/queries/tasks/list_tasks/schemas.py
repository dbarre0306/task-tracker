import uuid
from datetime import date

from pydantic import BaseModel

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.pagination import PagedRequest, ResponseMetadata
from app.shared.http.rpc import OkResponse


class TasksListRequest(PagedRequest):
    """`project_id`, `cursor` and `limit` (1-100, default 25), bound from the query string."""

    project_id: uuid.UUID


class AssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


class TaskListItemOut(BaseModel):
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


class TasksListResponse(OkResponse):
    tasks: list[TaskListItemOut]
    response_metadata: ResponseMetadata
