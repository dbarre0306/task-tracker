import uuid
from dataclasses import dataclass

from app.modules.teams.features.lock_team.unit_of_work import LockTeamUnitOfWork


@dataclass(frozen=True)
class LockTeam:
    team_id: uuid.UUID


async def handle(cmd: LockTeam, uow: LockTeamUnitOfWork) -> bool:
    """Row-lock the team until the transaction ends; False if there is no such team.

    `tags.create` takes it before counting the team's tags, so two creates can't both pass the
    cap. It is the first lock in the order team → project → membership → tasks.
    """
    return await uow.teams.lock(cmd.team_id)
