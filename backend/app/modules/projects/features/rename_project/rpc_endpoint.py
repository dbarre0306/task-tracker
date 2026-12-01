from fastapi import APIRouter, Depends

from app.modules.projects.features.rename_project import handler
from app.modules.projects.features.rename_project.schemas import (
    ProjectOut,
    ProjectsRenameRequest,
    ProjectsRenameResponse,
)
from app.modules.projects.features.rename_project.unit_of_work import (
    RenameProjectUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "projects.rename", response_model=ProjectsRenameResponse)
async def projects_rename(
    body: ProjectsRenameRequest,
    uow: RenameProjectUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsRenameResponse:
    await authorize(uow, actor, Action.PROJECT_WRITE, org_id=body.org_id)
    cmd = handler.RenameProject(body.org_id, body.key, body.name)
    p = await handler.handle(cmd, actor, uow)
    return ProjectsRenameResponse(
        project=ProjectOut(id=p.id, org_id=p.org_id, key=p.key, name=p.name)
    )
