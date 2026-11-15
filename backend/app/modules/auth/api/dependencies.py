import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.api.protocol import AuthApi
from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.persistence.session import SessionDep
from app.shared.security import hash_password


class SqlAuthApi:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._credentials = SqlPasswordCredentialRepository(session)

    async def create_password_credential(
        self, user_id: uuid.UUID, email: str, password: str
    ) -> None:
        self._credentials.add(PasswordCredential(user_id, email, hash_password(password)))
        await self._session.flush()


def get_auth_api(session: SessionDep) -> AuthApi:
    return SqlAuthApi(session)
