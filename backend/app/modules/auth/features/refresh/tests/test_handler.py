import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.refresh import handler
from app.modules.auth.features.refresh.handler import AuthTimings, Refresh
from app.modules.auth.features.refresh.unit_of_work import RefreshUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.errors import AuthError
from app.shared.security import decode_access_token, hash_refresh_token

NOW = datetime(2026, 1, 1, tzinfo=UTC)
USER_ID = uuid.uuid4()
SECRET = "test-secret-that-is-at-least-32-bytes-long"
TIMINGS = AuthTimings(SECRET, timedelta(minutes=15), timedelta(days=7))
RAW = "raw-token-value"
EARLIER = NOW - timedelta(hours=1)


class FakeTokens:
    def __init__(self, *tokens: RefreshToken) -> None:
        self.items = {t.token_hash: t for t in tokens}
        self.added: list[RefreshToken] = []

    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        return self.items.get(token_hash)

    def add(self, token: RefreshToken) -> None:
        self.added.append(token)
        self.items[token.token_hash] = token


class FakeUoW(RefreshUnitOfWork):
    """Fake token repository behind the real unit of work type; `user` backs the faked
    users local endpoint (see `_fake_users_endpoint`)."""

    def __init__(self, token: RefreshToken | None, user: UserDTO | None) -> None:
        super().__init__(cast(AsyncSession, None))
        self.user = user
        self.tokens = FakeTokens(*([token] if token else []))

    @property
    def refresh_tokens(self) -> Any:
        return self.tokens


@pytest.fixture(autouse=True)
def _fake_users_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_user(uow: UnitOfWork, user_id: uuid.UUID) -> UserDTO | None:
        user = cast(FakeUoW, uow).user
        return user if user is not None and user.id == user_id else None

    monkeypatch.setattr(handler, "get_user", get_user)


def _token(**kw: object) -> RefreshToken:
    fields: dict[str, object] = {
        "user_id": USER_ID,
        "family_id": "fam",
        "token_hash": hash_refresh_token(RAW),
        "expires_at": NOW + timedelta(days=3),
    }
    fields.update(kw)
    return RefreshToken(**fields)  # type: ignore[arg-type]


def _user(active: bool = True) -> UserDTO:
    return UserDTO(id=USER_ID, email="a@x.com", full_name="Alice", is_active=active)


async def test_success_rotates_and_keeps_absolute_expiry() -> None:
    old = _token()
    uow = FakeUoW(old, _user())
    result = await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    assert decode_access_token(result.access_token, NOW, SECRET) == USER_ID
    assert old.used_at == NOW
    [new] = uow.tokens.added
    assert new.family_id == "fam"
    assert new.user_id == USER_ID
    assert new.expires_at == old.expires_at
    assert new.token_hash == hash_refresh_token(result.refresh_token)
    assert result.refresh_token != RAW


async def test_reuse_of_rotated_token_is_invalid_and_touches_nothing_else() -> None:
    uow = FakeUoW(_token(), _user())
    result = await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    [successor] = uow.tokens.added
    with pytest.raises(AuthError) as exc:
        await handler.handle(Refresh(RAW), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_auth"
    assert len(uow.tokens.added) == 1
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
    token: RefreshToken | None, user: UserDTO | None, raw: str | None
) -> None:
    uow = FakeUoW(token, user)
    with pytest.raises(AuthError) as exc:
        await handler.handle(Refresh(raw), uow, NOW, TIMINGS)
    assert exc.value.code == "invalid_auth"
    assert uow.tokens.added == []
    if token is not None:
        assert token.used_at in (None, EARLIER)
