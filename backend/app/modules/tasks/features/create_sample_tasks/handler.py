import uuid
from dataclasses import dataclass
from datetime import date, datetime

from app.modules.tasks.domain.task import Priority, Task, TaskStatus, is_ordered_by_hand
from app.modules.tasks.features.create_sample_tasks.unit_of_work import (
    CreateSampleTasksUnitOfWork,
)
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class SampleTask:
    """A task as it would look after some history: already in progress, done or cancelled."""

    title: str
    description: str
    status: TaskStatus
    priority: Priority
    reporter_id: uuid.UUID
    assignee_id: uuid.UUID | None
    due_date: date | None
    finished_at: datetime | None  # when it was done or cancelled; None while open


@dataclass(frozen=True)
class CreateSampleTasks:
    project_id: uuid.UUID
    tasks: list[SampleTask]


async def handle(cmd: CreateSampleTasks, actor: Actor, uow: CreateSampleTasksUnitOfWork) -> int:
    """Add the sample tasks to the project in the given order; return how many.

    Seeds a new workspace's projects with a believable history, so it skips what `tasks.create`
    does for a person's action: no audit entries or webhook events, and no checks on assignees or
    WIP limits (the caller picked them from the team's members). The actor must still be allowed
    to write tasks in the project's team. Open tasks are appended to the bottom of their column;
    done and cancelled ones have no position, as on the board.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("project")
    await uow.authorize(actor, Action.TASK_WRITE, team_id=project.team_id)
    next_positions: dict[TaskStatus, int] = {}
    for sample in cmd.tasks:
        position = None
        if is_ordered_by_hand(sample.status):
            if sample.status not in next_positions:
                next_positions[sample.status] = await uow.tasks.next_position(
                    project.id, sample.status
                )
            position = next_positions[sample.status]
            next_positions[sample.status] += 1
        task = Task(
            project_id=project.id,
            project_key=project.key,
            number=await uow.allocate_task_number(project.id),
            title=sample.title,
            reporter_id=sample.reporter_id,
            status=sample.status,
            priority=sample.priority,
            description=sample.description,
            assignee_id=sample.assignee_id,
            due_date=sample.due_date,
            position=position,
            finished_at=sample.finished_at,
        )
        await uow.tasks.add(task)
    return len(cmd.tasks)
