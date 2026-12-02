from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.projects.list_projects import handler
from app.queries.projects.list_projects.schemas import (
    ProjectOut,
    ProjectsListRequest,
    ProjectsListResponse,
)
from app.queries.projects.list_projects.unit_of_work import ListProjectsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "projects.list", response_model=ProjectsListResponse)
async def projects_list(
    params: Annotated[ProjectsListRequest, Query()],
    uow: ListProjectsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> ProjectsListResponse:
    cmd = handler.ListProjects(params.org_id, params.cursor, params.limit)
    page = await handler.handle(cmd, actor, uow)
    return ProjectsListResponse(
        projects=[ProjectOut.model_validate(p, from_attributes=True) for p in page.projects],
        response_metadata=ResponseMetadata(next_cursor=page.next_cursor),
    )
