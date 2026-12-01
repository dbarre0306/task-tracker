from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.projects.features.delete_project import handler
from app.modules.projects.features.delete_project.schemas import (
    ProjectsDeleteRequest,
    ProjectsDeleteResponse,
)
from app.modules.projects.features.delete_project.unit_of_work import (
    DeleteProjectUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "projects.delete", response_model=ProjectsDeleteResponse)
async def projects_delete(
    body: ProjectsDeleteRequest,
    uow: DeleteProjectUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    deleted_at: datetime = Depends(now),
) -> ProjectsDeleteResponse:
    await authorize(uow, actor, Action.PROJECT_DELETE, org_id=body.org_id)
    cmd = handler.DeleteProject(body.org_id, body.key, deleted_at)
    await handler.handle(cmd, actor, uow)
    return ProjectsDeleteResponse()
