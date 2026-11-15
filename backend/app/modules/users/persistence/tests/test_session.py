import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.user import User
from app.modules.users.persistence.mappers import start_mappers
from app.persistence.session import get_session, get_sessionmaker
from tests.factories import make_user

pytestmark = pytest.mark.db


async def test_get_session_is_shared_within_one_request(migrated_db: None) -> None:
    app = FastAPI()

    async def first(session: AsyncSession = Depends(get_session)) -> AsyncSession:
        return session

    async def second(session: AsyncSession = Depends(get_session)) -> AsyncSession:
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
