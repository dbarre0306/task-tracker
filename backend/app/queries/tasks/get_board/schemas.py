import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest

COLUMN_PAGE = 50
COLUMN_MAX = 500

ColumnLimit = Field(
    default=COLUMN_PAGE,
    ge=1,
    le=COLUMN_MAX,
    description=f"How many cards to send from the top of the column (default {COLUMN_PAGE}).",
)


class TasksBoardRequest(RpcRequest):
    """The project, and how many cards to send from the top of each column (1-500, default
    50): a column's "show more" asks again with a larger limit for that column."""

    project_id: uuid.UUID
    limit_todo: int = ColumnLimit
    limit_in_progress: int = ColumnLimit
    limit_done: int = ColumnLimit
    limit_cancelled: int = ColumnLimit

    def limits(self) -> dict[TaskStatus, int]:
        return {
            TaskStatus.TODO: self.limit_todo,
            TaskStatus.IN_PROGRESS: self.limit_in_progress,
            TaskStatus.DONE: self.limit_done,
            TaskStatus.CANCELLED: self.limit_cancelled,
        }


class BoardAssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


class TaskTagOut(BaseModel):
    id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool


class BoardCardOut(BaseModel):
    id: uuid.UUID
    number: int
    key: str
    title: str
    status: TaskStatus
    priority: Priority
    position: int | None = Field(description="0 at the top; null when done or cancelled.")
    finished_at: datetime | None = Field(description="When it was done or cancelled.")
    assignee: BoardAssigneeOut | None
    due_date: date | None
    tags: list[TaskTagOut]


class BoardColumnOut(BaseModel):
    status: TaskStatus
    total: int = Field(description="Tasks in the column, including those past its limit.")
    older: int = Field(description="Done or cancelled tasks that have left the board (by age).")


class TasksBoardResponse(OkResponse):
    """The top cards of each column, by status, then position (0 at the top) in to do and in
    progress, and latest `finished_at` first in done and cancelled.

    `columns` has every status in board order with its counts. Done and cancelled tasks leave
    the board `finished_shown_days` after they were finished; the list still has them.
    """

    tasks: list[BoardCardOut]
    columns: list[BoardColumnOut]
    finished_shown_days: int
