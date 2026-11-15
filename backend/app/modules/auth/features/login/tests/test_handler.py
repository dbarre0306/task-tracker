import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.login import handler
from app.modules.auth.features.login.handler import AuthTimings, Login
from app.modules.users.domain.user import User
from app.shared.domain.errors import AuthError
from app.shared.security import DUMMY_HASH, decode_access_token, hash_password, hash_refresh_token

NOW = datetime(2026, 1, 1, tzinfo=UTC)
USER_ID = uuid.uuid4()
SECRET = "test-secret-that-is-at-least-32-bytes-long"
TIMINGS = AuthTimings(SECRET, timedelta(minutes=15), timedelta(days=7))


class FakeUsers:
    def __init__(self, *users: User) -> None:
        self.items = {u.id: u for u in users}

    async def get(self, user_id: uuid.UUID) -> User | None:
        return self.items.get(user_id)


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


class FakeUoW:
    def __init__(self, *users: User) -> None:
        self.users = FakeUsers(*users)
        self.password_credentials = FakeCredentials(
            *(PasswordCredential(u.id, u.email, hash_password("s3cretpass")) for u in users)
        )
        self.refresh_tokens = FakeTokens()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


def _user(active: bool = True) -> User:
    return User("alice@x.com", "Alice", is_active=active, id=USER_ID)


async def test_success_stores_refresh_token() -> None:
    uow = FakeUoW(_user())
    result = await handler.handle(Login("Alice@x.com", "s3cretpass"), uow, NOW, TIMINGS)
    assert decode_access_token(result.access_token, NOW, SECRET) == USER_ID
    assert uow.commits == 1
    [stored] = uow.refresh_tokens.added
    assert stored.token_hash == hash_refresh_token(result.refresh_token)
    assert stored.expires_at == NOW + timedelta(days=7)
    assert stored.user_id == USER_ID
    assert stored.family_id


async def test_family_id_new_per_login() -> None:
    uow = FakeUoW(_user())
    await handler.handle(Login("alice@x.com", "s3cretpass"), uow, NOW, TIMINGS)
    await handler.handle(Login("alice@x.com", "s3cretpass"), uow, NOW, TIMINGS)
    a, b = uow.refresh_tokens.added
    assert a.family_id != b.family_id


@pytest.mark.parametrize(
    ("uow", "password"),
    [
        (FakeUoW(_user()), "wrong-password"),
        (FakeUoW(), "s3cretpass"),
        (FakeUoW(_user(active=False)), "s3cretpass"),
    ],
)
async def test_invalid_credentials(uow: FakeUoW, password: str) -> None:
    with pytest.raises(AuthError) as exc:
        await handler.handle(Login("alice@x.com", password), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_credentials"
    assert uow.commits == 0
    assert uow.refresh_tokens.added == []


async def test_unknown_email_still_verifies_against_dummy_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def spy(plain: str, hashed: str) -> bool:
        calls.append(hashed)
        return False

    monkeypatch.setattr(handler, "verify_password", spy)
    with pytest.raises(AuthError):
        await handler.handle(Login("nobody@x.com", "whatever1"), FakeUoW(), NOW, TIMINGS)
    assert calls == [DUMMY_HASH]
