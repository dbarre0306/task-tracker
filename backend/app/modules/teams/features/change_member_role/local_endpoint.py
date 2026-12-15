import uuid

from app.modules.teams.features.change_member_role.handler import ChangeMemberRole, handle
from app.modules.teams.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.modules.teams.shared.dto import RoleChangeDTO
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.permissions import Role

__all__ = ["RoleChangeDTO", "change_member_role"]


async def change_member_role(
    uow: UnitOfWork, *, team_id: uuid.UUID, user_id: uuid.UUID, role: Role, actor_id: uuid.UUID
) -> RoleChangeDTO:
    """Call from another module with the caller's unit of work, after authorizing the actor to
    manage the team; never commits. `NotFound` for a non-member, `last_owner` for demoting the
    only owner.
    """
    changed = await handle(
        ChangeMemberRole(team_id, user_id, role, actor_id), uow.derive(ChangeMemberRoleUnitOfWork)
    )
    m = changed.member
    return RoleChangeDTO(
        user_id=m.user_id,
        email=m.email,
        full_name=m.full_name,
        role=m.role,
        previous_role=changed.previous_role,
        wip_limit=m.wip_limit,
    )
