import uuid
from dataclasses import dataclass

from app.queries.orgs.get_org.model import OrgDetail
from app.queries.orgs.get_org.unit_of_work import GetOrgUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetOrg:
    org_id: uuid.UUID


async def handle(cmd: GetOrg, actor: Actor, uow: GetOrgUnitOfWork) -> OrgDetail:
    """The org, if the actor may read it."""
    await authorize(uow, actor, Action.ORG_READ, org_id=cmd.org_id)
    org = await uow.org_detail.get(cmd.org_id)
    if org is None:
        raise NotFound("organization")
    return org
