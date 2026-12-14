import uuid
from dataclasses import dataclass

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.teams.domain.team_member import TeamMember
from app.modules.teams.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Action, Role


@dataclass(frozen=True)
class AddMember:
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


def is_outside_workspace(user: UserDTO, team: Team) -> bool:
    """True when the user belongs to another workspace than the team."""
    return user.workspace_id != team.workspace_id


async def record_member_added(
    uow: AddMemberUnitOfWork, actor: Actor, membership: Membership
) -> None:
    """Audit that the actor gave the membership's user their role in the team."""
    await uow.record_entry(
        team_id=membership.team_id,
        actor_id=actor.user_id,
        action="team.member_added",
        entity_type="membership",
        entity_id=membership.id,
        changes={"user_id": str(membership.user_id), "after": {"role": membership.role.value}},
    )


async def handle(cmd: AddMember, actor: Actor, uow: AddMemberUnitOfWork) -> TeamMember:
    """Give the existing user the role in the team, audited.

    Only users of the team's own workspace can be found: someone in another workspace gets the
    same `user_not_found` as an unknown id, so workspaces can't learn about each other.
    """
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    team = await uow.teams.get(cmd.team_id)
    user = await uow.get_user(cmd.user_id)
    if team is None or user is None or is_outside_workspace(user, team):
        raise DomainValidationError("user_not_found", "No such user in this workspace.")
    if await uow.memberships.get(user.id, cmd.team_id) is not None:
        raise DomainValidationError("already_member", "That user is already a member.")
    membership = Membership(user_id=user.id, team_id=cmd.team_id, role=cmd.role)
    await uow.memberships.add(membership)
    await record_member_added(uow, actor, membership)
    return TeamMember(user.id, user.email, user.full_name, cmd.role, membership.wip_limit)
