from fastapi import APIRouter, Depends

from app.modules.orgs.features.create_org import handler
from app.modules.orgs.features.create_org.schemas import OrgsCreateRequest, OrgsCreateResponse
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork, get_uow
from app.modules.orgs.shared.schemas import OrgOut
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "orgs.create", response_model=OrgsCreateResponse)
async def orgs_create(
    body: OrgsCreateRequest,
    uow: CreateOrgUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsCreateResponse:
    result = await handler.handle(handler.CreateOrg(body.name, body.slug), actor, uow)
    org = result.org
    return OrgsCreateResponse(org=OrgOut(id=org.id, name=org.name, slug=org.slug, role=result.role))
