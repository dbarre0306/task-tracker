import uuid
from dataclasses import dataclass

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.teams.domain.team_with_role import TeamWithRole
from app.modules.teams.features.create_team.unit_of_work import CreateTeamUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import AuthError
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class CreateTeam:
    name: str
    slug: str


async def handle(cmd: CreateTeam, actor: Actor, uow: CreateTeamUnitOfWork) -> TeamWithRole:
    """Create the team in the actor's workspace with the actor as its owner, audited in the same
    transaction. The slug only has to be unique within that workspace."""
    team = Team(name=cmd.name, slug=cmd.slug, workspace_id=await workspace_of(uow, actor))
    await uow.teams.add(team)
    await uow.memberships.add(Membership(user_id=actor.user_id, team_id=team.id, role=Role.OWNER))
    await uow.record_entry(
        team_id=team.id,
        actor_id=actor.user_id,
        action="team.created",
        entity_type="team",
        entity_id=team.id,
        changes={"after": {"name": team.name, "slug": team.slug}},
    )
    return TeamWithRole(team, Role.OWNER)


async def workspace_of(uow: CreateTeamUnitOfWork, actor: Actor) -> uuid.UUID:
    """The id of the workspace the actor belongs to (a token for a vanished user is refused)."""
    user = await uow.get_user(actor.user_id)
    if user is None:
        raise AuthError("invalid_auth")
    return user.workspace_id
