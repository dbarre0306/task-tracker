import uuid

from app.modules.teams.features.lock_membership.handler import LockMembership, handle
from app.modules.teams.features.lock_membership.unit_of_work import LockMembershipUnitOfWork
from app.modules.teams.shared.dto import MembershipDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["MembershipDTO", "lock_membership"]


async def lock_membership(
    uow: UnitOfWork, user_id: uuid.UUID, team_id: uuid.UUID
) -> MembershipDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    membership = await handle(
        LockMembership(user_id, team_id), uow.derive(LockMembershipUnitOfWork)
    )
    return MembershipDTO.model_validate(membership) if membership is not None else None
