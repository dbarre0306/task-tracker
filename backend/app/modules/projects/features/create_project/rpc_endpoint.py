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
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "projects.create", response_model=ProjectsCreateResponse)
async def projects_create(
    body: ProjectsCreateRequest,
    uow: CreateProjectUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsCreateResponse:
    cmd = handler.CreateProject(body.team_id, body.name, body.key)
    project = await handler.handle(cmd, actor, uow)
    return ProjectsCreateResponse(
        project=ProjectOut(
            id=project.id, team_id=project.team_id, key=project.key, name=project.name
        )
    )
