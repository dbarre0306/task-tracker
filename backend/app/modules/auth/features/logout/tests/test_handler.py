import uuid
from datetime import UTC, datetime

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.logout.handler import Logout, handle
from app.modules.auth.features.logout.unit_of_work import LogoutUnitOfWork
from app.shared.security import hash_refresh_token
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 1, 1, tzinfo=UTC)


class FakeTokens:
    def __init__(self, *tokens: RefreshToken) -> None:
        self.items = list(tokens)

    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        return next((t for t in self.items if t.token_hash == token_hash), None)

    async def revoke_family(self, family_id: str, now: datetime) -> None:
        for t in self.items:
            if t.family_id == family_id and t.revoked_at is None:
                t.revoked_at = now


def FakeUoW(*tokens: RefreshToken) -> LogoutUnitOfWork:  # noqa: N802
    return fake_uow(LogoutUnitOfWork, refresh_tokens=FakeTokens(*tokens))


def _tok(raw: str, family: str) -> RefreshToken:
    return RefreshToken(uuid.uuid4(), family, hash_refresh_token(raw), NOW)


async def test_revokes_whole_family_only() -> None:
    a1, a2, b = _tok("a1", "A"), _tok("a2", "A"), _tok("b", "B")
    uow = FakeUoW(a1, a2, b)
    await handle(Logout("a1"), uow, NOW)
    assert a1.revoked_at == NOW
    assert a2.revoked_at == NOW
    assert b.revoked_at is None


async def test_unknown_token_noop() -> None:
    b = _tok("b", "B")
    uow = FakeUoW(b)
    await handle(Logout("nope"), uow, NOW)
    assert b.revoked_at is None


async def test_none_token_noop() -> None:
    uow = FakeUoW()
    await handle(Logout(None), uow, NOW)
