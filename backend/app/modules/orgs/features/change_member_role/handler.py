import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import DomainValidationError, NotFound
from app.shared.domain.permissions import Action, Role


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


async def record_role_changed(
    uow: ChangeMemberRoleUnitOfWork, actor: Actor, membership: Membership, previous_role: Role
) -> None:
    """Audit that the actor moved the membership's user from the previous role to its role."""
    await uow.record_entry(
        org_id=membership.org_id,
        actor_id=actor.user_id,
        action="org.member_role_changed",
        entity_type="membership",
        entity_id=membership.id,
        changes={
            "user_id": str(membership.user_id),
            "before": {"role": previous_role.value},
            "after": {"role": membership.role.value},
        },
    )


async def handle(cmd: ChangeMemberRole, actor: Actor, uow: ChangeMemberRoleUnitOfWork) -> OrgMember:
    """Give the org's member a new role, audited when it actually changes."""
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    owners = await uow.memberships.lock_owners(cmd.org_id)
    membership = await uow.memberships.get(cmd.user_id, cmd.org_id)
    user = await uow.get_user(cmd.user_id) if membership is not None else None
    if membership is None or user is None:
        raise NotFound("member")
    if is_removing_last_owner(cmd, owners):
        raise DomainValidationError("last_owner", "An organization needs at least one owner.")
    previous_role = membership.role
    membership.role = cmd.role
    if previous_role != cmd.role:
        await record_role_changed(uow, actor, membership, previous_role)
    return OrgMember(user.id, user.email, user.full_name, membership.role)
