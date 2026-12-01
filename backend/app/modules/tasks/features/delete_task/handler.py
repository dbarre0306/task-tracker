import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.tasks.features.delete_task.events import TASK_DELETED, task_deleted_payload
from app.modules.tasks.features.delete_task.unit_of_work import DeleteTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class DeleteTask:
    task_id: uuid.UUID
    deleted_at: datetime


async def handle(cmd: DeleteTask, actor: Actor, uow: DeleteTaskUnitOfWork) -> None:
    """Hide the task (the row is kept, so it can be recovered).

    The actor must be allowed to write tasks in the task's org. A missing or already deleted task,
    one in a deleted project and one in an org the actor is not in all give the same `NotFound`,
    so ids don't leak existence. A "task deleted" event is queued for the org's webhooks.
    """
    task = await uow.tasks.get(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.TASK_WRITE, org_id=project.org_id)
    task.deleted_at = cmd.deleted_at
    payload = task_deleted_payload(task, cmd.deleted_at)
    await uow.enqueue_event(project.org_id, TASK_DELETED, payload)
