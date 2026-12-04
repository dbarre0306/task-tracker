from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.tasks.domain.task import TaskEdits
from app.modules.tasks.features.update_task import handler
from app.modules.tasks.features.update_task.schemas import (
    TaskOut,
    TasksUpdateRequest,
    TasksUpdateResponse,
)
from app.modules.tasks.features.update_task.unit_of_work import UpdateTaskUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()

EDITABLE = ("title", "description", "status", "priority", "assignee_id", "due_date")


def edits_sent(body: TasksUpdateRequest) -> TaskEdits:
    """The fields the request names, null ones included: a field left out is not edited."""
    return TaskEdits(
        **{name: getattr(body, name) for name in EDITABLE if name in body.model_fields_set}
    )


@rpc_post(router, "tasks.update", response_model=TasksUpdateResponse)
async def tasks_update(
    body: TasksUpdateRequest,
    uow: UpdateTaskUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    edited_at: datetime = Depends(now),
) -> TasksUpdateResponse:
    cmd = handler.UpdateTask(body.task_id, body.version, edits_sent(body), edited_at)
    task = await handler.handle(cmd, actor, uow)
    return TasksUpdateResponse(task=TaskOut.model_validate(task, from_attributes=True))
