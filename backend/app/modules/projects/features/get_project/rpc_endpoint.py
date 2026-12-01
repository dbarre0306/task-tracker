from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.projects.features.get_project import handler
from app.modules.projects.features.get_project.schemas import (
    ProjectOut,
    ProjectsGetRequest,
    ProjectsGetResponse,
)
from app.modules.projects.features.get_project.unit_of_work import GetProjectUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "projects.get", response_model=ProjectsGetResponse)
async def projects_get(
    params: Annotated[ProjectsGetRequest, Query()],
    uow: GetProjectUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsGetResponse:
    p = await handler.handle(handler.GetProject(params.org_id, params.key), actor, uow)
    return ProjectsGetResponse(project=ProjectOut(id=p.id, org_id=p.org_id, key=p.key, name=p.name))
