import uuid

from app.modules.teams.features.owns_a_team.handler import OwnsATeam, handle
from app.modules.teams.features.owns_a_team.unit_of_work import OwnsATeamUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def owns_a_team(uow: UnitOfWork, user_id: uuid.UUID) -> bool:
    """Whether the user owns at least one team, in the caller's transaction; never commits."""
    return await handle(OwnsATeam(user_id), uow.derive(OwnsATeamUnitOfWork))
