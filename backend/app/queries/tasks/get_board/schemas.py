import uuid
from datetime import date

from pydantic import BaseModel

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksBoardRequest(RpcRequest):
    project_id: uuid.UUID


class BoardAssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


class BoardCardOut(BaseModel):
    id: uuid.UUID
    number: int
    key: str
    title: str
    status: TaskStatus
    priority: Priority
    position: int
    assignee: BoardAssigneeOut | None
    due_date: date | None


class TasksBoardResponse(OkResponse):
    """The project's live tasks by status, then position (0 at the top of a column).

    `has_more` is true when the project has more tasks than a board shows (1000).
    """

    tasks: list[BoardCardOut]
    has_more: bool
