import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.login import handler
from app.modules.auth.features.login.handler import AuthTimings, Login
from app.modules.auth.features.login.unit_of_work import LoginUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.domain.errors import AuthError
from app.shared.security import DUMMY_HASH, decode_access_token, hash_password, hash_refresh_token
from tests.helpers.uow import fake_uow

WORKSPACE_ID = uuid.uuid4()

NOW = datetime(2026, 1, 1, tzinfo=UTC)
USER_ID = uuid.uuid4()
SECRET = "test-secret-that-is-at-least-32-bytes-long"
TIMINGS = AuthTimings(SECRET, timedelta(minutes=15), timedelta(days=7))


class FakeCredentials:
    def __init__(self, *credentials: PasswordCredential) -> None:
        self.items = {c.email: c for c in credentials}

    async def get_by_email(self, email: str) -> PasswordCredential | None:
        return self.items.get(email)


class FakeTokens:
    def __init__(self) -> None:
        self.added: list[RefreshToken] = []

    def add(self, token: RefreshToken) -> None:
        self.added.append(token)


def _user(active: bool = True) -> UserDTO:
    return UserDTO(
        id=USER_ID,
        email="alice@x.com",
        full_name="Alice",
        workspace_id=WORKSPACE_ID,
        is_active=active,
    )


def _setup(*users: UserDTO) -> tuple[LoginUnitOfWork, FakeTokens]:
    """A unit of work with fake repositories, and the users lookup faked to match."""
    by_id = {u.id: u for u in users}

    async def get_user(user_id: uuid.UUID) -> UserDTO | None:
        return by_id.get(user_id)

    tokens = FakeTokens()
    credentials = FakeCredentials(
        *(PasswordCredential(u.id, u.email, hash_password("s3cretpass")) for u in users)
    )
    uow = fake_uow(
        LoginUnitOfWork, credentials=credentials, refresh_tokens=tokens, get_user=get_user
    )
    return uow, tokens


async def test_success_stores_refresh_token() -> None:
    uow, tokens = _setup(_user())
    result = await handler.handle(Login("Alice@x.com", "s3cretpass"), uow, NOW, TIMINGS)
    assert decode_access_token(result.access_token, NOW, SECRET) == USER_ID
    assert result.user == _user()
    [stored] = tokens.added
    assert stored.token_hash == hash_refresh_token(result.refresh_token)
    assert stored.expires_at == NOW + timedelta(days=7)
    assert stored.user_id == USER_ID
    assert stored.family_id


async def test_family_id_new_per_login() -> None:
    uow, tokens = _setup(_user())
    await handler.handle(Login("alice@x.com", "s3cretpass"), uow, NOW, TIMINGS)
    await handler.handle(Login("alice@x.com", "s3cretpass"), uow, NOW, TIMINGS)
    a, b = tokens.added
    assert a.family_id != b.family_id


@pytest.mark.parametrize(
    ("users", "password"),
    [
        ([_user()], "wrong-password"),
        ([], "s3cretpass"),
        ([_user(active=False)], "s3cretpass"),
    ],
)
async def test_invalid_credentials(users: list[UserDTO], password: str) -> None:
    uow, tokens = _setup(*users)
    with pytest.raises(AuthError) as exc:
        await handler.handle(Login("alice@x.com", password), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_credentials"
    assert tokens.added == []


async def test_unknown_email_still_verifies_against_dummy_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def spy(plain: str, hashed: str) -> bool:
        calls.append(hashed)
        return False

    uow, _ = _setup()
    monkeypatch.setattr(handler, "verify_password", spy)
    with pytest.raises(AuthError):
        await handler.handle(Login("nobody@x.com", "whatever1"), uow, NOW, TIMINGS)
    assert calls == [DUMMY_HASH]
