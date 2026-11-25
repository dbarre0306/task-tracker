import uuid

from app.modules.users.domain.user import User
from app.modules.users.features.get_user.handler import GetUser, GetUserHandler
from app.modules.users.features.get_user.unit_of_work import GetUserUnitOfWork
from tests.helpers.uow import fake_uow


class FakeUsers:
    def __init__(self, users: list[User]) -> None:
        self._users = {u.id: u for u in users}

    async def get(self, user_id: uuid.UUID) -> User | None:
        return self._users.get(user_id)


def _handler(*users: User) -> GetUserHandler:
    return GetUserHandler(fake_uow(GetUserUnitOfWork, users=FakeUsers(list(users))))


async def test_returns_the_user() -> None:
    user = User("a@x.com", "A")

    assert await _handler(user).handle(GetUser(user.id)) is user


async def test_returns_none_when_missing() -> None:
    assert await _handler().handle(GetUser(uuid.uuid4())) is None
