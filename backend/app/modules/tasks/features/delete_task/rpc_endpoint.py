from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.tasks.features.delete_task import handler
from app.modules.tasks.features.delete_task.schemas import (
    TasksDeleteRequest,
    TasksDeleteResponse,
)
from app.modules.tasks.features.delete_task.unit_of_work import DeleteTaskUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tasks.delete", response_model=TasksDeleteResponse)
async def tasks_delete(
    body: TasksDeleteRequest,
    uow: DeleteTaskUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    deleted_at: datetime = Depends(now),
) -> TasksDeleteResponse:
    await handler.handle(handler.DeleteTask(body.task_id, deleted_at), actor, uow)
    return TasksDeleteResponse()
