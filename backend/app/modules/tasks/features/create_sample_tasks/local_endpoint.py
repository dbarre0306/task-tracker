import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.modules.tasks.features.create_sample_tasks.handler import (
    CreateSampleTasks,
    SampleTask,
    handle,
)
from app.modules.tasks.features.create_sample_tasks.unit_of_work import (
    CreateSampleTasksUnitOfWork,
)
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor


class SampleTaskDTO(BaseModel):
    """One sample task, as another module describes it."""

    model_config = ConfigDict(frozen=True)

    title: str
    description: str = ""
    status: Literal["todo", "in_progress", "done", "cancelled"] = "todo"
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    reporter_id: uuid.UUID
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None
    finished_at: datetime | None = None
    tag_ids: frozenset[uuid.UUID] = frozenset()


async def create_sample_tasks(
    uow: UnitOfWork, actor_id: uuid.UUID, project_id: uuid.UUID, tasks: list[SampleTaskDTO]
) -> int:
    """Add sample tasks (with their status, history and tags) to the project in the caller's
    transaction; return how many. Never commits."""
    samples = [
        SampleTask(
            title=t.title,
            description=t.description,
            status=TaskStatus(t.status),
            priority=Priority(t.priority),
            reporter_id=t.reporter_id,
            assignee_id=t.assignee_id,
            due_date=t.due_date,
            finished_at=t.finished_at,
            tag_ids=t.tag_ids,
        )
        for t in tasks
    ]
    cmd = CreateSampleTasks(project_id, samples)
    return await handle(cmd, Actor(actor_id), uow.derive(CreateSampleTasksUnitOfWork))
