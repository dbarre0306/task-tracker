from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.tasks.list_tasks import handler
from app.queries.tasks.list_tasks.schemas import (
    TaskListItemOut,
    TasksListRequest,
    TasksListResponse,
)
from app.queries.tasks.list_tasks.unit_of_work import ListTasksUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "tasks.list", response_model=TasksListResponse)
async def tasks_list(
    params: Annotated[TasksListRequest, Query()],
    uow: ListTasksUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksListResponse:
    cmd = handler.ListTasks(
        params.project_id, params.filters(), params.sort, params.dir, params.limit
    )
    page = await handler.handle(cmd, actor, uow)
    return TasksListResponse(
        tasks=[TaskListItemOut.model_validate(t, from_attributes=True) for t in page.tasks],
        has_more=page.has_more,
    )
