import uuid
from dataclasses import dataclass
from datetime import date, datetime

from app.modules.tasks.domain.errors import UnknownTags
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
    tag_ids: frozenset[uuid.UUID] = frozenset()


@dataclass(frozen=True)
class CreateSampleTasks:
    project_id: uuid.UUID
    tasks: list[SampleTask]


async def check_tags_are_the_teams(
    uow: CreateSampleTasksUnitOfWork, team_id: uuid.UUID, samples: list[SampleTask]
) -> None:
    """Raise `UnknownTags` unless every tag on the samples is one of the team's."""
    wanted = frozenset(tag_id for sample in samples for tag_id in sample.tag_ids)
    if not wanted:
        return
    found = {tag.id for tag in await uow.find_tags(team_id, wanted)}
    if unknown := wanted - found:
        raise UnknownTags(sorted(str(tag_id) for tag_id in unknown))


async def handle(cmd: CreateSampleTasks, actor: Actor, uow: CreateSampleTasksUnitOfWork) -> int:
    """Add the sample tasks to the project in the given order; return how many.

    Seeds a new workspace's projects with a believable history, so it skips what `tasks.create`
    does for a person's action: no audit entries or webhook events, and no checks on assignees or
    WIP limits (the caller picked them from the team's members). The actor must still be allowed
    to write tasks in the project's team. Open tasks are appended to the bottom of their column;
    done and cancelled ones have no position, as on the board. Tags must be the team's
    (`unknown_tag` otherwise) and may be inactive: the tasks are history, tagged before that.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("project")
    await uow.authorize(actor, Action.TASK_WRITE, team_id=project.team_id)
    await check_tags_are_the_teams(uow, project.team_id, cmd.tasks)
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
        if sample.tag_ids:
            await uow.tasks.replace_tags(task.id, sample.tag_ids)
    return len(cmd.tasks)
