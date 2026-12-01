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
    cursor: str
    limit: int


async def handle(cmd: ListTasks, actor: Actor, uow: ListTasksUnitOfWork) -> tuple[list[Task], str]:
    """One page of the project's tasks, newest first, and the next page's cursor.

    Anyone in the project's org may list. The cursor is `""` on the last page.

    A missing or deleted project gets the same `NotFound` as one in an org the actor is not in,
    so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.ORG_READ, org_id=project.org_id)
    return await uow.tasks.list_for_project(project.id, limit=cmd.limit, cursor=cmd.cursor or None)
