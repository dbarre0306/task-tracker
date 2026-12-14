import uuid
from dataclasses import dataclass

from app.modules.teams.features.owns_a_team.unit_of_work import OwnsATeamUnitOfWork


@dataclass(frozen=True)
class OwnsATeam:
    user_id: uuid.UUID


async def handle(cmd: OwnsATeam, uow: OwnsATeamUnitOfWork) -> bool:
    """The user owns at least one team. Users only join teams of their own workspace, so this is
    the workspace-wide rule for who may create people (`users.create`)."""
    return await uow.memberships.owns_any_team(cmd.user_id)
