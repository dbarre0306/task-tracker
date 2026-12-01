import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.features.get_membership.unit_of_work import GetMembershipUnitOfWork


@dataclass(frozen=True)
class GetMembership:
    user_id: uuid.UUID
    org_id: uuid.UUID


async def handle(cmd: GetMembership, uow: GetMembershipUnitOfWork) -> Membership | None:
    return await uow.memberships.get(cmd.user_id, cmd.org_id)
