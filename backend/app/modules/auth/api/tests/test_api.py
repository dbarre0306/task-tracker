import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.api import AuthApi
from app.modules.auth.api.dependencies import SqlAuthApi, get_auth_api
from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.modules.users.api import UsersApi
from app.modules.users.api.dependencies import get_users_api
from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.db import insert_user

pytestmark = pytest.mark.db


async def _credential_for(db_session: AsyncSession, email: str) -> PasswordCredential | None:
    return await SqlPasswordCredentialRepository(db_session).get_by_email(email)


async def test_create_password_credential_stores_argon2_hash_and_flushes(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    await commit_session(db_session)
    api: AuthApi = SqlAuthApi(db_session)

    await api.create_password_credential(user.id, user.email, "s3cretpass")

    stored = await _credential_for(db_session, user.email)  # flushed: visible in this session
    assert stored is not None
    assert stored.user_id == user.id
    assert stored.password_hash != "s3cretpass"
    assert stored.password_hash.startswith("$argon2")
    async with get_sessionmaker()() as other:
        assert await SqlPasswordCredentialRepository(other).get_by_email(user.email) is None


async def test_apis_in_one_request_share_one_session(migrated_db: None) -> None:
    app = FastAPI()

    @app.get("/same")
    async def same(
        users: UsersApi = Depends(get_users_api), auth: AuthApi = Depends(get_auth_api)
    ) -> bool:
        return users._session is auth._session  # type: ignore[attr-defined]  # noqa: SLF001

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        response = await c.get("/same")
    assert response.json() is True
