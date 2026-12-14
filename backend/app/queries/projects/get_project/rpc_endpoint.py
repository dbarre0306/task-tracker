from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.projects.get_project import handler
from app.queries.projects.get_project.schemas import (
    ProjectOut,
    ProjectsGetRequest,
    ProjectsGetResponse,
)
from app.queries.projects.get_project.unit_of_work import GetProjectUnitOfWork, get_uow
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
    project = await handler.handle(handler.GetProject(params.team_id, params.key), actor, uow)
    return ProjectsGetResponse(project=ProjectOut.model_validate(project, from_attributes=True))
