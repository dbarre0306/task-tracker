import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.get_org.unit_of_work import GetOrgUnitOfWork
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class GetOrg:
    org_id: uuid.UUID


async def handle(cmd: GetOrg, uow: GetOrgUnitOfWork) -> Organization:
    org = await uow.organizations.get(cmd.org_id)
    if org is None:
        raise NotFound("organization")
    return org
