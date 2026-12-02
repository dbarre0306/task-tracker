from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.tasks.features.list_tasks import handler
from app.modules.tasks.features.list_tasks.schemas import (
    TaskListItemOut,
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
    page = await handler.handle(cmd, actor, uow)
    return TasksListResponse(
        tasks=[
            TaskListItemOut.model_validate(
                {
                    **TaskOut.model_validate(t, from_attributes=True).model_dump(),
                    "assignee_name": page.assignee_names.get(t.assignee_id)
                    if t.assignee_id
                    else None,
                }
            )
            for t in page.tasks
        ],
        response_metadata=ResponseMetadata(next_cursor=page.next_cursor),
    )
