from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.orgs.features.list_my_orgs import handler
from app.modules.orgs.features.list_my_orgs.schemas import OrgsListRequest, OrgsListResponse
from app.modules.orgs.features.list_my_orgs.unit_of_work import ListMyOrgsUnitOfWork, get_uow
from app.modules.orgs.shared.schemas import OrgOut
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "orgs.list", response_model=OrgsListResponse, verb="GET")
async def orgs_list(
    params: Annotated[OrgsListRequest, Query()],
    uow: ListMyOrgsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsListResponse:
    page, next_cursor = await handler.handle(
        handler.ListMyOrgs(params.cursor, params.limit), actor, uow
    )
    return OrgsListResponse(
        orgs=[OrgOut(id=o.org.id, name=o.org.name, slug=o.org.slug, role=o.role) for o in page],
        response_metadata=ResponseMetadata(next_cursor=next_cursor),
    )
