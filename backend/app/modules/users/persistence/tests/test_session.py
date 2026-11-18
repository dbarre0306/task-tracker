import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.user import User
from app.modules.users.persistence.mappers import start_mappers
from app.persistence.session import SessionDep, get_session, get_sessionmaker
from app.shared.domain.errors import DomainValidationError
from app.shared.http.errors import register_error_handlers
from tests.helpers.factories import make_user

pytestmark = pytest.mark.db


async def test_get_session_is_shared_within_one_request(migrated_db: None) -> None:
    app = FastAPI()

    async def first(session: SessionDep) -> AsyncSession:
        return session

    async def second(session: SessionDep) -> AsyncSession:
        return session

    @app.get("/same")
    async def same(a: AsyncSession = Depends(first), b: AsyncSession = Depends(second)) -> bool:
        return a is b

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        response = await c.get("/same")
    assert response.json() is True


async def test_get_session_rolls_back_uncommitted_work(migrated_db: None) -> None:
    start_mappers()
    user = make_user()
    gen = get_session()
    session = await anext(gen)
    session.add(user)
    await session.flush()
    await gen.aclose()

    async with get_sessionmaker()() as fresh:
        assert await fresh.get(User, user.id) is None


def _app() -> FastAPI:
    start_mappers()
    app = FastAPI()
    register_error_handlers(app)
    return app


async def _post(app: FastAPI) -> tuple[int, dict[str, object]]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        response = await c.post("/go")
    return response.status_code, response.json()


async def _exists(user_id: object) -> bool:
    async with get_sessionmaker()() as fresh:
        return await fresh.get(User, user_id) is not None


async def test_endpoint_persists_without_explicit_commit(migrated_db: None) -> None:
    app = _app()
    user = make_user()

    @app.post("/go")
    async def go(session: SessionDep) -> dict[str, bool]:
        session.add(user)
        return {"ok": True}

    status, _ = await _post(app)
    assert status == 200
    assert await _exists(user.id)


async def test_commit_conflict_returns_error_envelope_not_200(migrated_db: None) -> None:
    app = _app()
    first = make_user()
    second = make_user(email=first.email)

    @app.post("/go")
    async def go(session: SessionDep) -> dict[str, bool]:
        session.add_all([first, second])
        return {"ok": True}

    status, body = await _post(app)
    assert status == 409
    assert body["error"] == "email_taken"
    assert not await _exists(first.id)


async def test_flush_time_conflict_returns_error_envelope(migrated_db: None) -> None:
    app = _app()
    first = make_user()
    second = make_user(email=first.email)

    @app.post("/go")
    async def go(session: SessionDep) -> dict[str, bool]:
        session.add_all([first, second])
        await session.flush()
        return {"ok": True}

    status, body = await _post(app)
    assert status == 409
    assert body["error"] == "email_taken"
    assert not await _exists(first.id)


async def test_exception_after_write_rolls_back(migrated_db: None) -> None:
    app = _app()
    user = make_user()

    @app.post("/go")
    async def go(session: SessionDep) -> dict[str, bool]:
        session.add(user)
        await session.flush()
        raise DomainValidationError("nope", "Rejected.")

    status, body = await _post(app)
    assert status == 409
    assert body["error"] == "nope"
    assert not await _exists(user.id)


def _break_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(self: AsyncSession) -> None:
        raise OperationalError("ROLLBACK", {}, Exception("connection lost"))

    monkeypatch.setattr(AsyncSession, "rollback", boom)


async def test_failing_rollback_does_not_replace_the_endpoint_error(
    migrated_db: None, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    app = _app()

    @app.post("/go")
    async def go(session: SessionDep) -> dict[str, bool]:
        raise DomainValidationError("nope", "Rejected.")

    _break_rollback(monkeypatch)
    status, body = await _post(app)

    assert status == 409
    assert body["error"] == "nope"
    assert "rollback failed" in caplog.text


async def test_failing_rollback_does_not_replace_a_translated_commit_error(
    migrated_db: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _app()
    first = make_user()
    second = make_user(email=first.email)

    @app.post("/go")
    async def go(session: SessionDep) -> dict[str, bool]:
        session.add_all([first, second])
        return {"ok": True}

    _break_rollback(monkeypatch)
    status, body = await _post(app)

    assert status == 409
    assert body["error"] == "email_taken"
