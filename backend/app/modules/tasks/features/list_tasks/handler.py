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


@dataclass(frozen=True)
class TaskPage:
    tasks: list[Task]
    """Display names of the assignees, by user id; an assignee with no user record is absent."""
    assignee_names: dict[uuid.UUID, str]
    next_cursor: str


def assignee_ids(tasks: list[Task]) -> list[uuid.UUID]:
    """The distinct users the tasks are assigned to."""
    return list({t.assignee_id for t in tasks if t.assignee_id is not None})


async def handle(cmd: ListTasks, actor: Actor, uow: ListTasksUnitOfWork) -> TaskPage:
    """One page of the project's tasks, newest first, with their assignees' names.

    Anyone in the project's org may list. The cursor is `""` on the last page. Names come from
    the user record, so a former member of the org is still named.

    A missing or deleted project gets the same `NotFound` as one in an org the actor is not in,
    so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.ORG_READ, org_id=project.org_id)
    tasks, next_cursor = await uow.tasks.list_for_project(
        project.id, limit=cmd.limit, cursor=cmd.cursor or None
    )
    ids = assignee_ids(tasks)
    users = await uow.get_users(ids) if ids else []
    return TaskPage(tasks, {u.id: u.full_name for u in users}, next_cursor)
