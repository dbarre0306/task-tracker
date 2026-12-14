import uuid

import pytest

from app.queries.teams.get_team import handler
from app.queries.teams.get_team.handler import GetTeam
from app.queries.teams.get_team.model import TeamDetail
from app.queries.teams.get_team.unit_of_work import GetTeamUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeTeamDetail:
    def __init__(self, *teams: TeamDetail) -> None:
        self.teams = {o.id: o for o in teams}
        self.asked: list[uuid.UUID] = []

    async def get(self, team_id: uuid.UUID) -> TeamDetail | None:
        self.asked.append(team_id)
        return self.teams.get(team_id)


async def test_returns_the_team() -> None:
    team = TeamDetail(uuid.uuid4(), "Acme", "acme")
    uow = fake_uow(GetTeamUnitOfWork, team_detail=FakeTeamDetail(team))

    assert await handler.handle(GetTeam(team.id), ACTOR, uow) is team


async def test_missing_team_is_not_found() -> None:
    uow = fake_uow(GetTeamUnitOfWork, team_detail=FakeTeamDetail())

    with pytest.raises(NotFound):
        await handler.handle(GetTeam(uuid.uuid4()), ACTOR, uow)


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    fake = FakeTeamDetail()
    uow = fake_uow(GetTeamUnitOfWork, team_detail=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(GetTeam(team_id), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_READ, team_id)]
    assert fake.asked == []
