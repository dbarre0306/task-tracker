import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class AddMember:
    org_id: uuid.UUID
    email: str
    role: Role


async def handle(cmd: AddMember, uow: AddMemberUnitOfWork) -> OrgMember:
    """Give the existing user with this email the role in the org."""
    user = await uow.get_user_by_email(cmd.email)
    if user is None:
        raise DomainValidationError("user_not_found", "No user has that email address.")
    if await uow.memberships.get(user.id, cmd.org_id) is not None:
        raise DomainValidationError("already_member", "That user is already a member.")
    await uow.memberships.add(Membership(user_id=user.id, org_id=cmd.org_id, role=cmd.role))
    return OrgMember(user.id, user.email, user.full_name, cmd.role)
