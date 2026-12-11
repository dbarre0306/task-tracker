import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.modules.tasks.domain.tagging import MAX_TAGS_PER_TASK
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class TasksSetTagsRequest(RpcRequest):
    """The task's whole new set of tags (empty removes them all); repeated ids count once."""

    task_id: uuid.UUID
    tag_ids: list[uuid.UUID] = Field(max_length=MAX_TAGS_PER_TASK)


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
    tag_ids: list[uuid.UUID] = Field(description="Sorted, so equal sets compare equal.")
    version: int


class TasksSetTagsResponse(OkResponse):
    task: TaskOut
