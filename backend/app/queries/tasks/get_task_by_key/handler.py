import uuid
from dataclasses import dataclass

from app.queries.tasks.get_task_by_key.model import TaskDetail
from app.queries.tasks.get_task_by_key.task_key import parse_task_key
from app.queries.tasks.get_task_by_key.unit_of_work import GetTaskByKeyUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetTaskByKey:
    org_id: uuid.UUID
    key: str


async def handle(cmd: GetTaskByKey, actor: Actor, uow: GetTaskByKeyUnitOfWork) -> TaskDetail:
    """The org's task with this key, such as `API-7`, and its assignee, for anyone in the org.

    A malformed key, an unknown project and an unknown number are all the same `NotFound`.
    """
    await authorize(uow, actor, Action.ORG_READ, org_id=cmd.org_id)
    parsed = parse_task_key(cmd.key)
    if parsed is None:
        raise NotFound("task")
    project_key, number = parsed
    project = await uow.find_project_by_key(cmd.org_id, project_key)
    if project is None:
        raise NotFound("task")
    task = await uow.task_detail.get_by_number(project.id, number)
    if task is None:
        raise NotFound("task")
    return task
