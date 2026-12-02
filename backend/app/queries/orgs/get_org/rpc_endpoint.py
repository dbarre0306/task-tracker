from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.orgs.get_org import handler
from app.queries.orgs.get_org.schemas import OrgInfo, OrgsInfoRequest, OrgsInfoResponse
from app.queries.orgs.get_org.unit_of_work import GetOrgUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "orgs.info", response_model=OrgsInfoResponse)
async def orgs_info(
    params: Annotated[OrgsInfoRequest, Query()],
    uow: GetOrgUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsInfoResponse:
    org = await handler.handle(handler.GetOrg(params.org_id), actor, uow)
    return OrgsInfoResponse(org=OrgInfo.model_validate(org, from_attributes=True))
