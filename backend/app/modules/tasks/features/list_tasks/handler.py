import uuid
from dataclasses import dataclass

from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListTasks:
    project_id: uuid.UUID


async def handle(cmd: ListTasks, actor: Actor, uow: ListTasksUnitOfWork) -> list[Task]:
    """The project's tasks, newest first, for anyone in its org.

    A missing or deleted project gets the same `NotFound` as one in an org the actor is not in,
    so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.ORG_READ, org_id=project.org_id)
    return await uow.tasks.list_for_project(project.id)
