from fastapi import APIRouter, Depends

from app.modules.tasks.features.create_task import handler
from app.modules.tasks.features.create_task.schemas import (
    TaskOut,
    TasksCreateRequest,
    TasksCreateResponse,
)
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tasks.create", response_model=TasksCreateResponse)
async def tasks_create(
    body: TasksCreateRequest,
    uow: CreateTaskUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksCreateResponse:
    cmd = handler.CreateTask(
        body.project_id,
        body.title,
        body.description,
        body.priority,
        body.assignee_id,
        body.due_date,
    )
    task = await handler.handle(cmd, actor, uow)
    return TasksCreateResponse(task=TaskOut.model_validate(task, from_attributes=True))
