import uuid

from app.modules.users.domain.user import User
from app.modules.users.features.get_user.handler import GetUser, GetUserHandler


class FakeUsers:
    def __init__(self, users: list[User]) -> None:
        self._users = {u.id: u for u in users}

    async def get(self, user_id: uuid.UUID) -> User | None:
        return self._users.get(user_id)


class FakeUoW:
    def __init__(self, users: list[User]) -> None:
        self.users = FakeUsers(users)


async def test_returns_the_user() -> None:
    user = User("a@x.com", "A")

    found = await GetUserHandler(FakeUoW([user])).handle(GetUser(user.id))

    assert found is user


async def test_returns_none_when_missing() -> None:
    assert await GetUserHandler(FakeUoW([])).handle(GetUser(uuid.uuid4())) is None
