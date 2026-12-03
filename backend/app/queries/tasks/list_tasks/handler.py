import uuid
from dataclasses import dataclass

from app.queries.tasks.list_tasks.model import SortDirection, TaskFilter, TaskListItem, TaskSort
from app.queries.tasks.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListTasks:
    project_id: uuid.UUID
    filters: TaskFilter
    sort: TaskSort
    direction: SortDirection
    limit: int


@dataclass(frozen=True)
class TaskPage:
    tasks: list[TaskListItem]
    has_more: bool


def required_action(filters: TaskFilter) -> Action:
    """Reading the live tasks needs membership; reading the deleted ones needs more."""
    return Action.TASK_VIEW_DELETED if filters.deleted else Action.ORG_READ


async def handle(cmd: ListTasks, actor: Actor, uow: ListTasksUnitOfWork) -> TaskPage:
    """The project's first `limit` tasks that pass the filters, in order, with assignee names.

    Anyone in the project's org may list the live tasks; only those allowed to see deleted tasks
    (owners) may list the deleted ones, and anyone else asking to gets `PermissionDenied`.
    `has_more` says whether more tasks follow. Names come from the user record (joined in by the
    query), so a former member of the org is still named.

    A missing or deleted project gets the same `NotFound` as one in an org the actor is not in,
    so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await uow.authorize(actor, required_action(cmd.filters), org_id=project.org_id)
    tasks, has_more = await uow.task_list.list_for_project(
        project.id, filters=cmd.filters, sort=cmd.sort, direction=cmd.direction, limit=cmd.limit
    )
    return TaskPage(tasks, has_more)
