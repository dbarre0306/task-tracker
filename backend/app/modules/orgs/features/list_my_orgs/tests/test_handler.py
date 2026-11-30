import uuid

from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.list_my_orgs import handler
from app.modules.orgs.features.list_my_orgs.handler import ListMyOrgs
from app.modules.orgs.features.list_my_orgs.unit_of_work import ListMyOrgsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeMemberships:
    def __init__(self, page: list[OrgWithRole], next_cursor: str) -> None:
        self.page = page
        self.next_cursor = next_cursor
        self.calls: list[tuple[uuid.UUID, int, str | None]] = []

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgWithRole], str]:
        self.calls.append((user_id, limit, cursor))
        return self.page, self.next_cursor


async def test_passes_actor_limit_and_cursor_and_returns_the_page() -> None:
    page = [OrgWithRole(Organization("Acme", "acme"), Role.OWNER)]
    memberships = FakeMemberships(page, "next")
    actor = Actor(user_id=uuid.uuid4())
    uow = fake_uow(ListMyOrgsUnitOfWork, memberships=memberships)

    result = await handler.handle(ListMyOrgs(cursor="abc", limit=7), actor, uow)

    assert result == (page, "next")
    assert memberships.calls == [(actor.user_id, 7, "abc")]


async def test_empty_cursor_means_first_page() -> None:
    memberships = FakeMemberships([], "")
    uow = fake_uow(ListMyOrgsUnitOfWork, memberships=memberships)

    await handler.handle(ListMyOrgs(cursor="", limit=25), Actor(user_id=uuid.uuid4()), uow)

    assert memberships.calls[0][2] is None
