from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.orgs.list_my_orgs import handler
from app.queries.orgs.list_my_orgs.schemas import OrgOut, OrgsListRequest, OrgsListResponse
from app.queries.orgs.list_my_orgs.unit_of_work import ListMyOrgsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "orgs.list", response_model=OrgsListResponse)
async def orgs_list(
    params: Annotated[OrgsListRequest, Query()],
    uow: ListMyOrgsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsListResponse:
    page = await handler.handle(handler.ListMyOrgs(params.cursor, params.limit), actor, uow)
    return OrgsListResponse(
        orgs=[OrgOut.model_validate(o, from_attributes=True) for o in page.orgs],
        response_metadata=ResponseMetadata(next_cursor=page.next_cursor),
    )
