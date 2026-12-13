import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Action, Role


@dataclass(frozen=True)
class AddMember:
    org_id: uuid.UUID
    email: str
    role: Role


def is_outside_workspace(user: UserDTO, org: Organization) -> bool:
    """True when the user belongs to another workspace than the org."""
    return user.workspace_id != org.workspace_id


async def record_member_added(
    uow: AddMemberUnitOfWork, actor: Actor, membership: Membership
) -> None:
    """Audit that the actor gave the membership's user their role in the org."""
    await uow.record_entry(
        org_id=membership.org_id,
        actor_id=actor.user_id,
        action="org.member_added",
        entity_type="membership",
        entity_id=membership.id,
        changes={"user_id": str(membership.user_id), "after": {"role": membership.role.value}},
    )


async def handle(cmd: AddMember, actor: Actor, uow: AddMemberUnitOfWork) -> OrgMember:
    """Give the existing user with this email the role in the org, audited.

    Only users of the org's own workspace can be found: someone in another workspace gets the
    same `user_not_found` as an unknown address, so workspaces can't learn about each other.
    """
    await uow.authorize(actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    org = await uow.organizations.get(cmd.org_id)
    user = await uow.get_user_by_email(cmd.email)
    if org is None or user is None or is_outside_workspace(user, org):
        raise DomainValidationError("user_not_found", "No user has that email address.")
    if await uow.memberships.get(user.id, cmd.org_id) is not None:
        raise DomainValidationError("already_member", "That user is already a member.")
    membership = Membership(user_id=user.id, org_id=cmd.org_id, role=cmd.role)
    await uow.memberships.add(membership)
    await record_member_added(uow, actor, membership)
    return OrgMember(user.id, user.email, user.full_name, cmd.role, membership.wip_limit)
