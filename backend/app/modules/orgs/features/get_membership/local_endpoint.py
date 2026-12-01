import uuid

from app.modules.orgs.features.get_membership.handler import GetMembership, GetMembershipHandler
from app.modules.orgs.features.get_membership.unit_of_work import GetMembershipUnitOfWork
from app.modules.orgs.shared.dto import MembershipDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["MembershipDTO", "get_membership"]


async def get_membership(
    uow: UnitOfWork, user_id: uuid.UUID, org_id: uuid.UUID
) -> MembershipDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    membership = await GetMembershipHandler(uow.derive(GetMembershipUnitOfWork)).handle(
        GetMembership(user_id, org_id)
    )
    return MembershipDTO.model_validate(membership) if membership is not None else None
