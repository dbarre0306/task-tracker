import uuid
from dataclasses import dataclass

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team_member import TeamMember
from app.modules.teams.features.set_member_wip_limit.unit_of_work import (
    SetMemberWipLimitUnitOfWork,
)
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class SetMemberWipLimit:
    team_id: uuid.UUID
    user_id: uuid.UUID
    wip_limit: int | None
    """The most tasks the member may have in progress at once; None removes the limit."""


async def record_wip_limit_changed(
    uow: SetMemberWipLimitUnitOfWork, actor: Actor, membership: Membership, previous: int | None
) -> None:
    """Audit that the actor changed the membership's WIP limit from `previous` to its own."""
    await uow.record_entry(
        team_id=membership.team_id,
        actor_id=actor.user_id,
        action="team.member_wip_limit_changed",
        entity_type="membership",
        entity_id=membership.id,
        changes={
            "user_id": str(membership.user_id),
            "before": {"wip_limit": previous},
            "after": {"wip_limit": membership.wip_limit},
        },
    )


async def handle(
    cmd: SetMemberWipLimit, actor: Actor, uow: SetMemberWipLimitUnitOfWork
) -> TeamMember:
    """Set how many tasks the team's member may have in progress at once, audited when it changes.

    Owners only. Tasks already in progress stay so even if they now exceed the limit: it only
    stops the member from starting more.
    """
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    membership = await uow.memberships.get(cmd.user_id, cmd.team_id)
    user = await uow.get_user(cmd.user_id) if membership is not None else None
    if membership is None or user is None:
        raise NotFound("member")
    previous = membership.wip_limit
    membership.wip_limit = cmd.wip_limit
    if previous != cmd.wip_limit:
        await record_wip_limit_changed(uow, actor, membership, previous)
    return TeamMember(user.id, user.email, user.full_name, membership.role, membership.wip_limit)
