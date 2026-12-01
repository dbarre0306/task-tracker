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
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "projects.get", response_model=ProjectsGetResponse, verb="GET")
async def projects_get(
    params: Annotated[ProjectsGetRequest, Query()],
    uow: GetProjectUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsGetResponse:
    await authorize(uow, actor, Action.ORG_READ, org_id=params.org_id)
    p = await handler.handle(handler.GetProject(params.org_id, params.key), uow)
    return ProjectsGetResponse(project=ProjectOut(id=p.id, org_id=p.org_id, key=p.key, name=p.name))
