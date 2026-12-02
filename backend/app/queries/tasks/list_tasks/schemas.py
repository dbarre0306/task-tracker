import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.list_tasks.model import SortDirection, TaskSort
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksListRequest(RpcRequest):
    """The project, its sort (default: newest first) and `limit` (1-100, default 25)."""

    project_id: uuid.UUID
    sort: TaskSort = TaskSort.KEY
    dir: SortDirection = SortDirection.DESC
    limit: int = Field(default=25, ge=1, le=100)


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
    has_more: bool
