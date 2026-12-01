from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.projects.features.list_projects import handler
from app.modules.projects.features.list_projects.schemas import (
    ProjectOut,
    ProjectsListRequest,
    ProjectsListResponse,
)
from app.modules.projects.features.list_projects.unit_of_work import ListProjectsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "projects.list", response_model=ProjectsListResponse, verb="GET")
async def projects_list(
    params: Annotated[ProjectsListRequest, Query()],
    uow: ListProjectsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsListResponse:
    await authorize(uow, actor, Action.ORG_READ, org_id=params.org_id)
    cmd = handler.ListProjects(params.org_id, params.cursor, params.limit)
    projects, next_cursor = await handler.handle(cmd, uow)
    return ProjectsListResponse(
        projects=[ProjectOut(id=p.id, org_id=p.org_id, key=p.key, name=p.name) for p in projects],
        response_metadata=ResponseMetadata(next_cursor=next_cursor),
    )
