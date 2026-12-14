import uuid

from app.queries.teams.list_my_teams import handler
from app.queries.teams.list_my_teams.handler import ListMyTeams
from app.queries.teams.list_my_teams.model import TeamListItem
from app.queries.teams.list_my_teams.unit_of_work import ListMyTeamsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeMyTeams:
    def __init__(self, page: list[TeamListItem], next_cursor: str) -> None:
        self.page = page
        self.next_cursor = next_cursor
        self.calls: list[tuple[uuid.UUID, int, str | None]] = []

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[TeamListItem], str]:
        self.calls.append((user_id, limit, cursor))
        return self.page, self.next_cursor


async def test_passes_actor_limit_and_cursor_and_returns_the_page() -> None:
    page = [TeamListItem(uuid.uuid4(), "Acme", "acme", Role.OWNER)]
    my_teams = FakeMyTeams(page, "next")
    actor = Actor(user_id=uuid.uuid4())
    uow = fake_uow(ListMyTeamsUnitOfWork, my_teams=my_teams)

    result = await handler.handle(ListMyTeams(cursor="abc", limit=7), actor, uow)

    assert (result.teams, result.next_cursor) == (page, "next")
    assert my_teams.calls == [(actor.user_id, 7, "abc")]


async def test_empty_cursor_means_first_page() -> None:
    my_teams = FakeMyTeams([], "")
    uow = fake_uow(ListMyTeamsUnitOfWork, my_teams=my_teams)

    await handler.handle(ListMyTeams(cursor="", limit=25), Actor(user_id=uuid.uuid4()), uow)

    assert my_teams.calls[0][2] is None
