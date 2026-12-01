import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Action, Role


@dataclass(frozen=True)
class AddMember:
    org_id: uuid.UUID
    email: str
    role: Role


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
    """Give the existing user with this email the role in the org, audited."""
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    user = await uow.get_user_by_email(cmd.email)
    if user is None:
        raise DomainValidationError("user_not_found", "No user has that email address.")
    if await uow.memberships.get(user.id, cmd.org_id) is not None:
        raise DomainValidationError("already_member", "That user is already a member.")
    membership = Membership(user_id=user.id, org_id=cmd.org_id, role=cmd.role)
    await uow.memberships.add(membership)
    await record_member_added(uow, actor, membership)
    return OrgMember(user.id, user.email, user.full_name, cmd.role)
