import uuid
from dataclasses import dataclass

from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class CreateTask:
    project_id: uuid.UUID
    title: str


async def handle(cmd: CreateTask, actor: Actor, uow: CreateTaskUnitOfWork) -> Task:
    """Create a task in the project, reported by the actor.

    The actor must be allowed to write tasks in the project's org. A missing project gets the same
    `NotFound` as one in an org the actor is not in, so ids don't leak existence.
    The task starts as a medium-priority to-do.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.TASK_WRITE, org_id=project.org_id)
    number = await uow.tasks.next_number(project.id)
    task = Task(project_id=project.id, number=number, title=cmd.title, reporter_id=actor.user_id)
    await uow.tasks.add(task)
    return task
