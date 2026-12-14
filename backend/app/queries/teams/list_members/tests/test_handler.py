import uuid

import pytest

from app.queries.teams.list_members import handler
from app.queries.teams.list_members.handler import ListMembers
from app.queries.teams.list_members.model import Member
from app.queries.teams.list_members.unit_of_work import ListMembersUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeMemberList:
    """Returns the members of the team it is asked for, and remembers what it was asked."""

    def __init__(self, members: dict[uuid.UUID, list[Member]] | None = None) -> None:
        self._members = members or {}
        self.asked: list[uuid.UUID] = []

    async def list_for_team(self, team_id: uuid.UUID) -> list[Member]:
        self.asked.append(team_id)
        return self._members.get(team_id, [])


def _member(name: str, role: Role = Role.VIEWER) -> Member:
    return Member(uuid.uuid4(), f"{name}@x.com", name, role, 3)


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_returns_the_members_as_the_query_gave_them_in_its_order() -> None:
    team_id = uuid.uuid4()
    bob, ann = _member("bob", Role.CONTRIBUTOR), _member("ann", Role.OWNER)
    uow = fake_uow(ListMembersUnitOfWork, member_list=FakeMemberList({team_id: [bob, ann]}))

    assert await handler.handle(ListMembers(team_id), ACTOR, uow) == [bob, ann]


async def test_team_without_members_lists_nothing() -> None:
    uow = fake_uow(ListMembersUnitOfWork, member_list=FakeMemberList())

    assert await handler.handle(ListMembers(uuid.uuid4()), ACTOR, uow) == []


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    fake = FakeMemberList()
    uow = fake_uow(ListMembersUnitOfWork, member_list=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(ListMembers(team_id), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_MANAGE, team_id)]
    assert fake.asked == []
