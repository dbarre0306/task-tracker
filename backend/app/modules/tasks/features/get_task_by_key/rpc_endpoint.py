from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.tasks.features.get_task_by_key import handler
from app.modules.tasks.features.get_task_by_key.schemas import (
    TaskOut,
    TasksGetByKeyRequest,
    TasksGetByKeyResponse,
)
from app.modules.tasks.features.get_task_by_key.unit_of_work import GetTaskByKeyUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "tasks.getByKey", response_model=TasksGetByKeyResponse)
async def tasks_get_by_key(
    params: Annotated[TasksGetByKeyRequest, Query()],
    uow: GetTaskByKeyUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksGetByKeyResponse:
    task = await handler.handle(handler.GetTaskByKey(params.org_id, params.key), actor, uow)
    return TasksGetByKeyResponse(task=TaskOut.model_validate(task, from_attributes=True))
