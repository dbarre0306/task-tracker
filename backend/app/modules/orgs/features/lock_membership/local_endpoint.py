import uuid

from app.modules.orgs.features.lock_membership.handler import LockMembership, handle
from app.modules.orgs.features.lock_membership.unit_of_work import LockMembershipUnitOfWork
from app.modules.orgs.shared.dto import MembershipDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["MembershipDTO", "lock_membership"]


async def lock_membership(
    uow: UnitOfWork, user_id: uuid.UUID, org_id: uuid.UUID
) -> MembershipDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    membership = await handle(LockMembership(user_id, org_id), uow.derive(LockMembershipUnitOfWork))
    return MembershipDTO.model_validate(membership) if membership is not None else None
