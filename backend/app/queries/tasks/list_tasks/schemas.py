import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.list_tasks.model import SortDirection, TaskFilter, TaskSort
from app.shared.http.rpc import OkResponse, RpcRequest

SEARCH_MAX = 200
# A GET argument is a list of at most 50 items (see CLAUDE.md), and a task has at most 20 tags.
TAGS_MAX = 50

SearchText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX)]


class TasksListRequest(RpcRequest):
    """The project, its filters, sort (default: newest first) and `limit` (1-100, default 25).

    Each filter left out lets every task through. `assignee` is a user id or `unassigned`;
    `search` is matched, ignoring case, against the key and title (not the description).
    `tags` (repeat the argument for each, up to 50) keeps the tasks that have any of them.
    `deleted` (owners only) lists only the deleted tasks.
    """

    project_id: uuid.UUID
    status: TaskStatus | None = None
    priority: Priority | None = None
    assignee: uuid.UUID | Literal["unassigned"] | None = None
    search: SearchText = ""
    tags: list[uuid.UUID] = Field(default_factory=list, max_length=TAGS_MAX)
    deleted: bool = False
    sort: TaskSort = TaskSort.KEY
    dir: SortDirection = SortDirection.DESC
    limit: int = Field(default=25, ge=1, le=100)

    def filters(self) -> TaskFilter:
        return TaskFilter(
            self.status,
            self.priority,
            self.assignee,
            self.search,
            self.deleted,
            frozenset(self.tags),
        )


class AssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


class TaskTagOut(BaseModel):
    id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool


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
    deleted_at: datetime | None
    tags: list[TaskTagOut]


class TasksListResponse(OkResponse):
    tasks: list[TaskListItemOut]
    has_more: bool
