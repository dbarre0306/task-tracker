import uuid
from datetime import date

import pytest

from app.queries.dashboard.get_dashboard import handler
from app.queries.dashboard.get_dashboard.handler import Dashboard, GetDashboard
from app.queries.dashboard.get_dashboard.model import (
    MyWork,
    OwnedTeams,
    Scope,
    TaskList,
    TeamRef,
    roles_that_can,
)
from app.queries.dashboard.get_dashboard.unit_of_work import GetDashboardUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
TODAY = date(2027, 3, 15)
EMPTY = TaskList([], 0)
MINE = MyWork(EMPTY, EMPTY, EMPTY, EMPTY, [], [])
OWNED = OwnedTeams([TeamRef(uuid.uuid4(), "Acme", "acme")], EMPTY, EMPTY, [], [])


class FakeDashboard:
    def __init__(self, owned: OwnedTeams | None = OWNED) -> None:
        self._owned = owned
        self.asked: list[tuple[object, ...]] = []

    async def my_work(self, user_id: uuid.UUID, scope: Scope) -> MyWork:
        self.asked.append(("mine", user_id, scope))
        return MINE

    async def owned_teams(
        self, user_id: uuid.UUID, scope: Scope, roles: frozenset[Role]
    ) -> OwnedTeams | None:
        self.asked.append(("owned", user_id, scope, roles))
        return self._owned


def _uow(fake: FakeDashboard) -> GetDashboardUnitOfWork:
    return fake_uow(GetDashboardUnitOfWork, dashboard=fake)


def test_the_owner_sections_are_for_the_roles_that_manage_a_team() -> None:
    assert roles_that_can(Action.TEAM_MANAGE) == {Role.OWNER}


async def test_every_team_of_the_actor_needs_no_authorization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    fake = FakeDashboard()

    result = await handler.handle(GetDashboard(TODAY, None, 10), ACTOR, _uow(fake))

    assert result == Dashboard(MINE, OWNED)
    assert spy.calls == []
    scope = Scope(TODAY, None, 10)
    assert fake.asked == [
        ("mine", ACTOR.user_id, scope),
        ("owned", ACTOR.user_id, scope, frozenset({Role.OWNER})),
    ]


async def test_one_team_must_be_the_actors(monkeypatch: pytest.MonkeyPatch) -> None:
    team_id = uuid.uuid4()
    spy = stub_authorize(monkeypatch)

    await handler.handle(GetDashboard(TODAY, team_id, 10), ACTOR, _uow(FakeDashboard()))

    assert spy.calls == [(ACTOR, Action.TEAM_READ, team_id)]


async def test_a_team_that_isnt_the_actors_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, NotFound("team"))
    fake = FakeDashboard()

    with pytest.raises(NotFound):
        await handler.handle(GetDashboard(TODAY, uuid.uuid4(), 10), ACTOR, _uow(fake))
    assert fake.asked == []


async def test_no_owner_sections_without_an_owned_team(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)

    result = await handler.handle(
        GetDashboard(TODAY, None, 10), ACTOR, _uow(FakeDashboard(owned=None))
    )

    assert result.owned is None
