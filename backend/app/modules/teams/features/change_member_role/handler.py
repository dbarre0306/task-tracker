import uuid
from dataclasses import dataclass

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team_member import TeamMember
from app.modules.teams.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.shared.domain.errors import DomainValidationError, NotFound
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class ChangeMemberRole:
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: Role
    actor_id: uuid.UUID
    """Who is changing the role, for the audit log; the caller has checked they may."""


@dataclass(frozen=True)
class RoleChanged:
    """The member with their new role, and the role they had before."""

    member: TeamMember
    previous_role: Role


def is_last_owner(owners: list[Membership], user_id: uuid.UUID) -> bool:
    """Whether the user is the team's one and only owner."""
    return [o.user_id for o in owners] == [user_id]


def is_removing_last_owner(cmd: ChangeMemberRole, owners: list[Membership]) -> bool:
    """Whether the command would take the team's only owner out of the owner role."""
    return cmd.role != Role.OWNER and is_last_owner(owners, cmd.user_id)


async def record_role_changed(
    uow: ChangeMemberRoleUnitOfWork,
    actor_id: uuid.UUID,
    membership: Membership,
    previous_role: Role,
) -> None:
    """Audit that the actor moved the membership's user from the previous role to its role."""
    await uow.record_entry(
        team_id=membership.team_id,
        actor_id=actor_id,
        action="team.member_role_changed",
        entity_type="membership",
        entity_id=membership.id,
        changes={
            "user_id": str(membership.user_id),
            "before": {"role": previous_role.value},
            "after": {"role": membership.role.value},
        },
    )


async def handle(cmd: ChangeMemberRole, uow: ChangeMemberRoleUnitOfWork) -> RoleChanged:
    """Give the team's member a new role, audited when it actually changes.

    The caller authorizes. Locks the team's owners, then the member's membership, so a concurrent
    assignment that checks their role waits for the change to commit (membership → tasks).
    """
    owners = await uow.memberships.lock_owners(cmd.team_id)
    membership = await uow.memberships.lock(cmd.user_id, cmd.team_id)
    user = await uow.get_user(cmd.user_id) if membership is not None else None
    if membership is None or user is None:
        raise NotFound("member")
    if is_removing_last_owner(cmd, owners):
        raise DomainValidationError("last_owner", "A team needs at least one owner.")
    previous_role = membership.role
    membership.role = cmd.role
    if previous_role != cmd.role:
        await record_role_changed(uow, cmd.actor_id, membership, previous_role)
    member = TeamMember(user.id, user.email, user.full_name, membership.role, membership.wip_limit)
    return RoleChanged(member, previous_role)
