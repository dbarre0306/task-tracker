import uuid
from dataclasses import dataclass

from app.modules.teams.domain.membership import Membership
from app.modules.teams.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class RemoveMember:
    team_id: uuid.UUID
    user_id: uuid.UUID


def is_last_owner(owners: list[Membership], user_id: uuid.UUID) -> bool:
    """Whether the user is the team's one and only owner."""
    return [o.user_id for o in owners] == [user_id]


async def record_member_removed(
    uow: RemoveMemberUnitOfWork, actor: Actor, membership: Membership
) -> None:
    """Audit that the actor took the membership's user out of the team."""
    await uow.record_entry(
        team_id=membership.team_id,
        actor_id=actor.user_id,
        action="team.member_removed",
        entity_type="membership",
        entity_id=membership.id,
        changes={"user_id": str(membership.user_id), "before": {"role": membership.role.value}},
    )


async def handle(cmd: RemoveMember, actor: Actor, uow: RemoveMemberUnitOfWork) -> None:
    """Take the user out of the team, which ends their access to it, audited."""
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    owners = await uow.memberships.lock_owners(cmd.team_id)
    membership = await uow.memberships.get(cmd.user_id, cmd.team_id)
    if membership is None:
        raise NotFound("member")
    if is_last_owner(owners, cmd.user_id):
        raise DomainValidationError("last_owner", "A team needs at least one owner.")
    await uow.memberships.remove(membership)
    await record_member_removed(uow, actor, membership)
