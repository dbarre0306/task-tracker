import pytest

from app.features.auth.me.handler import handle
from app.shared.actor import Actor
from app.shared.domain.entities.user import User
from app.shared.domain.errors import AuthError


class FakeUsers:
    def __init__(self, *users: User) -> None:
        self.items = {u.id: u for u in users}

    async def get(self, user_id: int) -> User | None:
        return self.items.get(user_id)


class FakeUoW:
    def __init__(self, *users: User) -> None:
        self.users = FakeUsers(*users)


def _user(is_active: bool = True) -> User:
    return User(email="a@example.com", password_hash="h", full_name="A", is_active=is_active, id=1)


async def test_returns_user() -> None:
    user = _user()
    assert await handle(Actor(1), FakeUoW(user)) is user


async def test_missing_user() -> None:
    with pytest.raises(AuthError) as ei:
        await handle(Actor(1), FakeUoW())
    assert ei.value.code == "invalid_auth"


async def test_inactive_user() -> None:
    with pytest.raises(AuthError) as ei:
        await handle(Actor(1), FakeUoW(_user(is_active=False)))
    assert ei.value.code == "invalid_auth"
