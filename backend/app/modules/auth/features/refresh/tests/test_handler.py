import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.refresh import handler
from app.modules.auth.features.refresh.handler import AuthTimings, Refresh
from app.modules.users.domain.user import User
from app.shared.domain.errors import AuthError
from app.shared.security import decode_access_token, hash_refresh_token

NOW = datetime(2026, 1, 1, tzinfo=UTC)
USER_ID = uuid.uuid4()
SECRET = "test-secret-that-is-at-least-32-bytes-long"
TIMINGS = AuthTimings(SECRET, timedelta(minutes=15), timedelta(days=7))
RAW = "raw-token-value"
EARLIER = NOW - timedelta(hours=1)


class FakeUsers:
    def __init__(self, *users: User) -> None:
        self.items = {u.id: u for u in users}

    async def get(self, user_id: uuid.UUID) -> User | None:
        return self.items.get(user_id)


class FakeTokens:
    def __init__(self, *tokens: RefreshToken) -> None:
        self.items = {t.token_hash: t for t in tokens}
        self.added: list[RefreshToken] = []

    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        return self.items.get(token_hash)

    def add(self, token: RefreshToken) -> None:
        self.added.append(token)
        self.items[token.token_hash] = token


class FakeUoW:
    def __init__(self, token: RefreshToken | None, user: User | None) -> None:
        self.users = FakeUsers(*([user] if user else []))
        self.refresh_tokens = FakeTokens(*([token] if token else []))
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


def _token(**kw: object) -> RefreshToken:
    fields: dict[str, object] = {
        "user_id": USER_ID,
        "family_id": "fam",
        "token_hash": hash_refresh_token(RAW),
        "expires_at": NOW + timedelta(days=3),
    }
    fields.update(kw)
    return RefreshToken(**fields)  # type: ignore[arg-type]


def _user(active: bool = True) -> User:
    return User("a@x.com", "Alice", is_active=active, id=USER_ID)


async def test_success_rotates_and_keeps_absolute_expiry() -> None:
    old = _token()
    uow = FakeUoW(old, _user())
    result = await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    assert decode_access_token(result.access_token, NOW, SECRET) == USER_ID
    assert uow.commits == 1
    assert old.used_at == NOW
    [new] = uow.refresh_tokens.added
    assert new.family_id == "fam"
    assert new.user_id == USER_ID
    assert new.expires_at == old.expires_at
    assert new.token_hash == hash_refresh_token(result.refresh_token)
    assert result.refresh_token != RAW


async def test_reuse_of_rotated_token_is_invalid_and_touches_nothing_else() -> None:
    uow = FakeUoW(_token(), _user())
    result = await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    [successor] = uow.refresh_tokens.added
    with pytest.raises(AuthError) as exc:
        await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_auth"
    assert uow.commits == 1
    assert len(uow.refresh_tokens.added) == 1
    assert successor.used_at is None
    assert successor.revoked_at is None
    await handler.handle(Refresh(result.refresh_token), uow, NOW, TIMINGS)


@pytest.mark.parametrize("field", ["used_at", "revoked_at"])
async def test_reuse_raises_distinguishable_error(field: str) -> None:
    uow = FakeUoW(_token(**{field: EARLIER}), _user())
    with pytest.raises(handler.TokenAlreadyUsed) as exc:
        await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_auth"


async def test_unknown_and_expired_are_not_reuse() -> None:
    for token in (None, _token(expires_at=EARLIER)):
        with pytest.raises(AuthError) as exc:
            await handler.handle(Refresh(RAW), FakeUoW(token, _user()), NOW, TIMINGS)
        assert not isinstance(exc.value, handler.TokenAlreadyUsed)


@pytest.mark.parametrize(
    ("token", "user", "raw"),
    [
        (_token(expires_at=NOW), _user(), RAW),
        (_token(expires_at=EARLIER), _user(), RAW),
        (_token(revoked_at=EARLIER), _user(), RAW),
        (_token(used_at=EARLIER), _user(), RAW),
        (None, _user(), RAW),
        (_token(), _user(), None),
        (_token(), _user(), ""),
        (_token(), _user(active=False), RAW),
        (_token(), None, RAW),
    ],
)
async def test_invalid_cases(
    token: RefreshToken | None, user: User | None, raw: str | None
) -> None:
    uow = FakeUoW(token, user)
    with pytest.raises(AuthError) as exc:
        await handler.handle(Refresh(raw), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_auth"
    assert uow.commits == 0
    assert uow.refresh_tokens.added == []
    if token is not None:
        assert token.used_at in (None, EARLIER)
