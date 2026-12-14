import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.persistence.tables import password_credentials


class SqlPasswordCredentialRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> PasswordCredential | None:
        result = await self._session.execute(
            select(PasswordCredential).where(password_credentials.c.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: uuid.UUID) -> PasswordCredential | None:
        result = await self._session.execute(
            select(PasswordCredential).where(password_credentials.c.user_id == user_id)
        )
        return result.scalar_one_or_none()

    def add(self, credential: PasswordCredential) -> None:
        self._session.add(credential)
