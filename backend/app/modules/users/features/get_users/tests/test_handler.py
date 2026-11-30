import uuid

from app.modules.users.domain.user import User
from app.modules.users.features.get_users.handler import GetUsers, GetUsersHandler
from app.modules.users.features.get_users.unit_of_work import GetUsersUnitOfWork
from tests.helpers.uow import fake_uow


class FakeUsers:
    def __init__(self, users: list[User]) -> None:
        self._users = {u.id: u for u in users}

    async def get_many(self, user_ids: list[uuid.UUID]) -> list[User]:
        return [self._users[i] for i in user_ids if i in self._users]


def _handler(*users: User) -> GetUsersHandler:
    return GetUsersHandler(fake_uow(GetUsersUnitOfWork, users=FakeUsers(list(users))))


async def test_returns_the_requested_users() -> None:
    a, b = User("a@x.com", "A"), User("b@x.com", "B")

    found = await _handler(a, b).handle(GetUsers([a.id, b.id]))

    assert found == [a, b]


async def test_skips_unknown_ids() -> None:
    a = User("a@x.com", "A")

    found = await _handler(a).handle(GetUsers([a.id, uuid.uuid4()]))

    assert found == [a]


async def test_no_ids_gives_no_users() -> None:
    assert await _handler().handle(GetUsers([])) == []
