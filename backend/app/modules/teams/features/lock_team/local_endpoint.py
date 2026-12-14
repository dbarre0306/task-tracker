import uuid

from app.modules.teams.features.lock_team.handler import LockTeam, handle
from app.modules.teams.features.lock_team.unit_of_work import LockTeamUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def lock_team(uow: UnitOfWork, team_id: uuid.UUID) -> bool:
    """Call from another module with the caller's unit of work; never commits."""
    return await handle(LockTeam(team_id), uow.derive(LockTeamUnitOfWork))
