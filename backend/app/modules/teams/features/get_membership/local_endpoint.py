import uuid

from app.modules.teams.features.get_membership.handler import GetMembership, handle
from app.modules.teams.features.get_membership.unit_of_work import GetMembershipUnitOfWork
from app.modules.teams.shared.dto import MembershipDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["MembershipDTO", "get_membership"]


async def get_membership(
    uow: UnitOfWork, user_id: uuid.UUID, team_id: uuid.UUID
) -> MembershipDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    membership = await handle(GetMembership(user_id, team_id), uow.derive(GetMembershipUnitOfWork))
    return MembershipDTO.model_validate(membership) if membership is not None else None
