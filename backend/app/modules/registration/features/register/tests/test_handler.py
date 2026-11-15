import uuid

import pytest

from app.modules.registration.features.register import handler
from app.modules.registration.features.register.handler import Register
from app.modules.users.api import UserInfo
from app.shared.domain.errors import DomainValidationError


class FakeUsers:
    def __init__(self) -> None:
        self.items: dict[str, UserInfo] = {}
        self.calls: list[str] = []

    async def get_by_email(self, email: str) -> UserInfo | None:
        return self.items.get(email)

    async def create(self, email: str, full_name: str) -> UserInfo:
        self.calls.append("create_user")
        user = UserInfo(uuid.uuid4(), email, full_name, True)
        self.items[email] = user
        return user


class FakeAuth:
    def __init__(self, calls: list[str]) -> None:
        self.calls = calls
        self.created: list[tuple[uuid.UUID, str, str]] = []

    async def create_password_credential(
        self, user_id: uuid.UUID, email: str, password: str
    ) -> None:
        self.calls.append("create_credential")
        self.created.append((user_id, email, password))


class FakeUoW:
    def __init__(self) -> None:
        self.users = FakeUsers()
        self.auth = FakeAuth(self.users.calls)


async def test_creates_user_then_credential_with_normalized_email_and_plain_password() -> None:
    uow = FakeUoW()
    user = await handler.handle(Register("Alice@X.com", "s3cretpass", "Alice"), uow)
    assert user.email == "alice@x.com"
    assert uow.users.calls == ["create_user", "create_credential"]
    assert uow.auth.created == [(user.id, "alice@x.com", "s3cretpass")]


async def test_duplicate_email_raises_email_taken() -> None:
    uow = FakeUoW()
    await handler.handle(Register("alice@x.com", "s3cretpass", "Alice"), uow)
    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(Register("ALICE@x.com", "otherpass1", "Other"), uow)
    assert exc.value.code == "email_taken"
    assert len(uow.auth.created) == 1
