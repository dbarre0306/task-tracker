import uuid

from app.modules.teams.features.lock_team import handler
from app.modules.teams.features.lock_team.handler import LockTeam
from app.modules.teams.features.lock_team.unit_of_work import LockTeamUnitOfWork
from tests.helpers.uow import fake_uow


class FakeTeams:
    def __init__(self, *team_ids: uuid.UUID) -> None:
        self.team_ids = set(team_ids)
        self.locked: list[uuid.UUID] = []

    async def lock(self, team_id: uuid.UUID) -> bool:
        self.locked.append(team_id)
        return team_id in self.team_ids


async def test_locks_the_team() -> None:
    team_id = uuid.uuid4()
    teams = FakeTeams(team_id)

    assert (
        await handler.handle(LockTeam(team_id), fake_uow(LockTeamUnitOfWork, teams=teams)) is True
    )
    assert teams.locked == [team_id]


async def test_unknown_team_is_false() -> None:
    uow = fake_uow(LockTeamUnitOfWork, teams=FakeTeams())

    assert await handler.handle(LockTeam(uuid.uuid4()), uow) is False
