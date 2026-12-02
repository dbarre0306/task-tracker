from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.tasks.get_task import handler
from app.queries.tasks.get_task.schemas import (
    TaskDetailOut,
    TasksGetRequest,
    TasksGetResponse,
)
from app.queries.tasks.get_task.unit_of_work import GetTaskUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "tasks.get", response_model=TasksGetResponse)
async def tasks_get(
    params: Annotated[TasksGetRequest, Query()],
    uow: GetTaskUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksGetResponse:
    task = await handler.handle(handler.GetTask(params.task_id), actor, uow)
    return TasksGetResponse(task=TaskDetailOut.model_validate(task, from_attributes=True))
