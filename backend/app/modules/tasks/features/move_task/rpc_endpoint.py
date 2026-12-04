from fastapi import APIRouter, Depends

from app.modules.tasks.features.move_task import handler
from app.modules.tasks.features.move_task.schemas import (
    TaskOut,
    TasksMoveRequest,
    TasksMoveResponse,
)
from app.modules.tasks.features.move_task.unit_of_work import MoveTaskUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tasks.move", response_model=TasksMoveResponse)
async def tasks_move(
    body: TasksMoveRequest,
    uow: MoveTaskUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksMoveResponse:
    cmd = handler.MoveTask(body.task_id, body.status, body.position)
    task = await handler.handle(cmd, actor, uow)
    return TasksMoveResponse(task=TaskOut.model_validate(task, from_attributes=True))
