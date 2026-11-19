from app.modules.users.domain.user import User
from app.modules.users.features.get_user_by_email.handler import (
    GetUserByEmail,
    GetUserByEmailHandler,
)


class FakeUsers:
    def __init__(self, users: list[User]) -> None:
        self._users = {u.email: u for u in users}

    async def get_by_email(self, email: str) -> User | None:
        return self._users.get(email)


class FakeUoW:
    def __init__(self, users: list[User]) -> None:
        self.users = FakeUsers(users)


async def test_returns_the_user() -> None:
    user = User("a@x.com", "A")

    found = await GetUserByEmailHandler(FakeUoW([user])).handle(GetUserByEmail("a@x.com"))

    assert found is user


async def test_returns_none_when_missing() -> None:
    handler = GetUserByEmailHandler(FakeUoW([]))

    assert await handler.handle(GetUserByEmail("nobody@x.com")) is None
