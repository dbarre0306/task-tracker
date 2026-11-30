import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.shared.domain.errors import DomainValidationError, NotFound
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class ChangeMemberRole:
    org_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


def is_last_owner(owners: list[Membership], user_id: uuid.UUID) -> bool:
    """Whether the user is the org's one and only owner."""
    return [o.user_id for o in owners] == [user_id]


def is_removing_last_owner(cmd: ChangeMemberRole, owners: list[Membership]) -> bool:
    """Whether the command would take the org's only owner out of the owner role."""
    return cmd.role != Role.OWNER and is_last_owner(owners, cmd.user_id)


async def handle(cmd: ChangeMemberRole, uow: ChangeMemberRoleUnitOfWork) -> OrgMember:
    """Give the org's member a new role."""
    owners = await uow.memberships.lock_owners(cmd.org_id)
    membership = await uow.memberships.get(cmd.user_id, cmd.org_id)
    user = await uow.get_user(cmd.user_id) if membership is not None else None
    if membership is None or user is None:
        raise NotFound("member")
    if is_removing_last_owner(cmd, owners):
        raise DomainValidationError("last_owner", "An organization needs at least one owner.")
    membership.role = cmd.role
    return OrgMember(user.id, user.email, user.full_name, membership.role)
