import pytest

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.registration.features.register import handler
from app.modules.registration.features.register.handler import Register
from app.modules.users.domain.user import User
from app.shared.domain.errors import DomainValidationError


class FakeUsers:
    def __init__(self) -> None:
        self.items: dict[str, User] = {}

    async def get_by_email(self, email: str) -> User | None:
        return self.items.get(email)

    def add(self, user: User) -> None:
        self.items[user.email] = user


class FakeCredentials:
    def __init__(self) -> None:
        self.added: list[PasswordCredential] = []

    def add(self, credential: PasswordCredential) -> None:
        self.added.append(credential)


class FakeUoW:
    def __init__(self) -> None:
        self.users = FakeUsers()
        self.password_credentials = FakeCredentials()
        self.commits = 0
        self.flushes = 0

    async def flush(self) -> None:
        self.flushes += 1

    async def commit(self) -> None:
        self.commits += 1


async def test_stores_hashed_password_and_lowercased_email() -> None:
    uow = FakeUoW()
    user = await handler.handle(Register("Alice@X.com", "s3cretpass", "Alice"), uow)
    assert user.email == "alice@x.com"
    [credential] = uow.password_credentials.added
    assert credential.user_id == user.id
    assert credential.email == "alice@x.com"
    assert credential.password_hash != "s3cretpass"
    assert credential.password_hash.startswith("$argon2")
    assert uow.users.items["alice@x.com"] is user
    assert uow.commits == 1


async def test_duplicate_email_raises_email_taken() -> None:
    uow = FakeUoW()
    await handler.handle(Register("alice@x.com", "s3cretpass", "Alice"), uow)
    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(Register("ALICE@x.com", "otherpass1", "Other"), uow)
    assert exc.value.code == "email_taken"
    assert uow.commits == 1
