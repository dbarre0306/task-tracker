from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.tables import password_credentials
from app.shared.domain.entities.password_credential import PasswordCredential


class SqlPasswordCredentialRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> PasswordCredential | None:
        result = await self._session.execute(
            select(PasswordCredential).where(password_credentials.c.email == email)
        )
        return result.scalar_one_or_none()

    def add(self, credential: PasswordCredential) -> None:
        self._session.add(credential)
