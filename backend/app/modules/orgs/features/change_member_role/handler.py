import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class ChangeMemberRole:
    org_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


async def handle(cmd: ChangeMemberRole, uow: ChangeMemberRoleUnitOfWork) -> OrgMember:
    """Give the org's member a new role."""
    membership = await uow.memberships.get(cmd.user_id, cmd.org_id)
    user = await uow.get_user(cmd.user_id) if membership is not None else None
    if membership is None or user is None:
        raise NotFound("member")
    membership.role = cmd.role
    return OrgMember(user.id, user.email, user.full_name, membership.role)
