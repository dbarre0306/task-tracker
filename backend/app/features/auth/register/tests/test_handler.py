import pytest

from app.features.auth.register import handler
from app.features.auth.register.handler import Register
from app.shared.domain.entities.user import User
from app.shared.domain.errors import DomainValidationError


class FakeUsers:
    def __init__(self) -> None:
        self.items: dict[str, User] = {}

    async def get_by_email(self, email: str) -> User | None:
        return self.items.get(email)

    def add(self, user: User) -> None:
        self.items[user.email] = user


class FakeUoW:
    def __init__(self) -> None:
        self.users = FakeUsers()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


async def test_stores_hashed_password_and_lowercased_email() -> None:
    uow = FakeUoW()
    user = await handler.handle(Register("Alice@X.com", "s3cretpass", "Alice"), uow)
    assert user.email == "alice@x.com"
    assert user.password_hash != "s3cretpass"
    assert user.password_hash.startswith("$argon2")
    assert uow.users.items["alice@x.com"] is user
    assert uow.commits == 1


async def test_duplicate_email_raises_email_taken() -> None:
    uow = FakeUoW()
    await handler.handle(Register("alice@x.com", "s3cretpass", "Alice"), uow)
    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(Register("ALICE@x.com", "otherpass1", "Other"), uow)
    assert exc.value.code == "email_taken"
    assert uow.commits == 1
