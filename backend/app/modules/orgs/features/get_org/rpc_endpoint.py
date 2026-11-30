from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.orgs.features.get_org import handler
from app.modules.orgs.features.get_org.schemas import OrgInfo, OrgsInfoRequest, OrgsInfoResponse
from app.modules.orgs.features.get_org.unit_of_work import GetOrgUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "orgs.info", response_model=OrgsInfoResponse, verb="GET")
async def orgs_info(
    params: Annotated[OrgsInfoRequest, Query()],
    uow: GetOrgUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsInfoResponse:
    await authorize(uow, actor, Action.ORG_READ, org_id=params.org_id)
    org = await handler.handle(handler.GetOrg(params.org_id), uow)
    return OrgsInfoResponse(org=OrgInfo(id=org.id, name=org.name, slug=org.slug))
