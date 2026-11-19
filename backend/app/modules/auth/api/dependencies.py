import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.api.protocol import AuthApi
from app.modules.auth.features.create_password_credential.handler import (
    CreatePasswordCredential,
    CreatePasswordCredentialHandler,
)
from app.modules.auth.persistence.unit_of_work import build_uow
from app.persistence.session import SessionDep


class SqlAuthApi:
    """Thin facade over the auth use cases, running them in the request's session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._create_password_credential = CreatePasswordCredentialHandler(build_uow(session))

    async def create_password_credential(
        self, user_id: uuid.UUID, email: str, password: str
    ) -> None:
        await self._create_password_credential.handle(
            CreatePasswordCredential(user_id, email, password)
        )
        await self._session.flush()


def get_auth_api(session: SessionDep) -> AuthApi:
    return SqlAuthApi(session)
