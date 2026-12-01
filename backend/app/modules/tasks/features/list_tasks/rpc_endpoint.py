from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.tasks.features.list_tasks import handler
from app.modules.tasks.features.list_tasks.schemas import (
    TaskOut,
    TasksListRequest,
    TasksListResponse,
)
from app.modules.tasks.features.list_tasks.unit_of_work import ListTasksUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "tasks.list", response_model=TasksListResponse)
async def tasks_list(
    params: Annotated[TasksListRequest, Query()],
    uow: ListTasksUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksListResponse:
    cmd = handler.ListTasks(params.project_id, params.cursor, params.limit)
    tasks, next_cursor = await handler.handle(cmd, actor, uow)
    return TasksListResponse(
        tasks=[TaskOut.model_validate(t, from_attributes=True) for t in tasks],
        response_metadata=ResponseMetadata(next_cursor=next_cursor),
    )
