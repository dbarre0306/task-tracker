from fastapi import APIRouter, Depends

from app.modules.tasks.features.create_task import handler
from app.modules.tasks.features.create_task.schemas import (
    TaskOut,
    TasksCreateRequest,
    TasksCreateResponse,
)
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tasks.create", response_model=TasksCreateResponse)
async def tasks_create(
    body: TasksCreateRequest,
    uow: CreateTaskUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TasksCreateResponse:
    project = await uow.find_project(body.project_id)
    if project is None:
        # Same answer as a project in an org the caller is not in, so ids don't leak existence.
        raise NotFound("organization")
    await authorize(uow, actor, Action.TASK_WRITE, org_id=project.org_id)
    cmd = handler.CreateTask(project.id, body.title)
    task = await handler.handle(cmd, actor, uow)
    return TasksCreateResponse(task=TaskOut.model_validate(task, from_attributes=True))
