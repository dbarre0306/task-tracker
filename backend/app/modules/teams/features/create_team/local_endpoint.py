import uuid

from app.modules.teams.features.create_team.handler import CreateTeam, handle
from app.modules.teams.features.create_team.unit_of_work import CreateTeamUnitOfWork
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor


async def create_team(uow: UnitOfWork, owner_id: uuid.UUID, name: str, slug: str) -> uuid.UUID:
    """Create the team in the owner's workspace, owned by them and audited, in the caller's
    transaction; return its id. Never commits."""
    result = await handle(CreateTeam(name, slug), Actor(owner_id), uow.derive(CreateTeamUnitOfWork))
    return result.team.id
