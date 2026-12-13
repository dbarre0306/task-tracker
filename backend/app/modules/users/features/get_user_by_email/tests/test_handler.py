import uuid

from app.modules.users.domain.user import User
from app.modules.users.features.get_user_by_email.handler import (
    GetUserByEmail,
    handle,
)
from app.modules.users.features.get_user_by_email.unit_of_work import GetUserByEmailUnitOfWork
from tests.helpers.uow import fake_uow


class FakeUsers:
    def __init__(self, users: list[User]) -> None:
        self._users = {u.email: u for u in users}

    async def get_by_email(self, email: str) -> User | None:
        return self._users.get(email)


def _uow(*users: User) -> GetUserByEmailUnitOfWork:
    return fake_uow(GetUserByEmailUnitOfWork, users=FakeUsers(list(users)))


async def test_returns_the_user() -> None:
    user = User("a@x.com", "A", uuid.UUID(int=1))

    assert await handle(GetUserByEmail("a@x.com"), _uow(user)) is user


async def test_returns_none_when_missing() -> None:
    assert await handle(GetUserByEmail("nobody@x.com"), _uow()) is None
