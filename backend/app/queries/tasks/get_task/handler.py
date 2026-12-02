import uuid
from dataclasses import dataclass

from app.queries.tasks.get_task.model import TaskDetail
from app.queries.tasks.get_task.unit_of_work import GetTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetTask:
    task_id: uuid.UUID


async def handle(cmd: GetTask, actor: Actor, uow: GetTaskUnitOfWork) -> TaskDetail:
    """The task with its assignee, for anyone in its project's org.

    A missing task, one in a deleted project and one in an org the actor is not in all give the
    same `NotFound`, so ids don't leak existence.
    """
    task = await uow.task_detail.get(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.ORG_READ, org_id=project.org_id)
    return task
