import uuid

import pytest

from app.modules.registration.features.register import handler
from app.modules.registration.features.register.handler import Register
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.errors import DomainValidationError
from tests.helpers.uow import fake_uow


class FakeLocalEndpoints:
    """Stands in for the users and auth local endpoints the handler calls."""

    def __init__(self) -> None:
        self.users: dict[str, UserDTO] = {}
        self.calls: list[str] = []
        self.credentials: list[tuple[uuid.UUID, str, str]] = []

    async def get_user_by_email(self, uow: UnitOfWork, email: str) -> UserDTO | None:
        return self.users.get(email)

    async def create_user(self, uow: UnitOfWork, email: str, full_name: str) -> UserDTO:
        self.calls.append("create_user")
        user = UserDTO(id=uuid.uuid4(), email=email, full_name=full_name, is_active=True)
        self.users[email] = user
        return user

    async def create_password_credential(
        self, uow: UnitOfWork, user_id: uuid.UUID, email: str, password: str
    ) -> None:
        self.calls.append("create_credential")
        self.credentials.append((user_id, email, password))


@pytest.fixture
def endpoints(monkeypatch: pytest.MonkeyPatch) -> FakeLocalEndpoints:
    fake = FakeLocalEndpoints()
    monkeypatch.setattr(handler, "get_user_by_email", fake.get_user_by_email)
    monkeypatch.setattr(handler, "create_user", fake.create_user)
    monkeypatch.setattr(handler, "create_password_credential", fake.create_password_credential)
    return fake


async def test_creates_user_then_credential_with_normalized_email_and_plain_password(
    endpoints: FakeLocalEndpoints,
) -> None:
    user = await handler.handle(
        Register("Alice@X.com", "s3cretpass", "Alice"), fake_uow(RegisterUnitOfWork)
    )
    assert user.email == "alice@x.com"
    assert endpoints.calls == ["create_user", "create_credential"]
    assert endpoints.credentials == [(user.id, "alice@x.com", "s3cretpass")]


async def test_duplicate_email_raises_email_taken(endpoints: FakeLocalEndpoints) -> None:
    uow = fake_uow(RegisterUnitOfWork)
    await handler.handle(Register("alice@x.com", "s3cretpass", "Alice"), uow)
    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(Register("ALICE@x.com", "otherpass1", "Other"), uow)
    assert exc.value.code == "email_taken"
    assert len(endpoints.credentials) == 1
