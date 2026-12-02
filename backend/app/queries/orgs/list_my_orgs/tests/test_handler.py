import uuid

from app.queries.orgs.list_my_orgs import handler
from app.queries.orgs.list_my_orgs.handler import ListMyOrgs
from app.queries.orgs.list_my_orgs.model import OrgListItem
from app.queries.orgs.list_my_orgs.unit_of_work import ListMyOrgsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeMyOrgs:
    def __init__(self, page: list[OrgListItem], next_cursor: str) -> None:
        self.page = page
        self.next_cursor = next_cursor
        self.calls: list[tuple[uuid.UUID, int, str | None]] = []

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgListItem], str]:
        self.calls.append((user_id, limit, cursor))
        return self.page, self.next_cursor


async def test_passes_actor_limit_and_cursor_and_returns_the_page() -> None:
    page = [OrgListItem(uuid.uuid4(), "Acme", "acme", Role.OWNER)]
    my_orgs = FakeMyOrgs(page, "next")
    actor = Actor(user_id=uuid.uuid4())
    uow = fake_uow(ListMyOrgsUnitOfWork, my_orgs=my_orgs)

    result = await handler.handle(ListMyOrgs(cursor="abc", limit=7), actor, uow)

    assert (result.orgs, result.next_cursor) == (page, "next")
    assert my_orgs.calls == [(actor.user_id, 7, "abc")]


async def test_empty_cursor_means_first_page() -> None:
    my_orgs = FakeMyOrgs([], "")
    uow = fake_uow(ListMyOrgsUnitOfWork, my_orgs=my_orgs)

    await handler.handle(ListMyOrgs(cursor="", limit=25), Actor(user_id=uuid.uuid4()), uow)

    assert my_orgs.calls[0][2] is None
