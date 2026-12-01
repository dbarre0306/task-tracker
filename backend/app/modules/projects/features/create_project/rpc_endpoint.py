from fastapi import APIRouter, Depends

from app.modules.projects.features.create_project import handler
from app.modules.projects.features.create_project.schemas import (
    ProjectOut,
    ProjectsCreateRequest,
    ProjectsCreateResponse,
)
from app.modules.projects.features.create_project.unit_of_work import (
    CreateProjectUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "projects.create", response_model=ProjectsCreateResponse)
async def projects_create(
    body: ProjectsCreateRequest,
    uow: CreateProjectUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsCreateResponse:
    await authorize(uow, actor, Action.PROJECT_WRITE, org_id=body.org_id)
    cmd = handler.CreateProject(body.org_id, body.name, body.key)
    project = await handler.handle(cmd, actor, uow)
    return ProjectsCreateResponse(
        project=ProjectOut(id=project.id, org_id=project.org_id, key=project.key, name=project.name)
    )
