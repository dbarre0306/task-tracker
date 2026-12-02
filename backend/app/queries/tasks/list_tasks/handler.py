import uuid
from dataclasses import dataclass

from app.queries.tasks.list_tasks.model import SortDirection, TaskListItem, TaskSort
from app.queries.tasks.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListTasks:
    project_id: uuid.UUID
    sort: TaskSort
    direction: SortDirection
    limit: int


@dataclass(frozen=True)
class TaskPage:
    tasks: list[TaskListItem]
    has_more: bool


async def handle(cmd: ListTasks, actor: Actor, uow: ListTasksUnitOfWork) -> TaskPage:
    """The first `limit` of the project's tasks in the asked order, with their assignees' names.

    Anyone in the project's org may list. `has_more` says whether more tasks follow. Names come
    from the user record (joined in by the query), so a former member of the org is still named.

    A missing or deleted project gets the same `NotFound` as one in an org the actor is not in,
    so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.ORG_READ, org_id=project.org_id)
    tasks, has_more = await uow.task_list.list_for_project(
        project.id, sort=cmd.sort, direction=cmd.direction, limit=cmd.limit
    )
    return TaskPage(tasks, has_more)
