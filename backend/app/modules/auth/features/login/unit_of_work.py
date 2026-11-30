import uuid

from app.modules.auth.domain.repositories import (
    PasswordCredentialRepository,
    RefreshTokenRepository,
)
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class LoginUnitOfWork(UnitOfWork):
    @property
    def credentials(self) -> PasswordCredentialRepository:
        return self.repo(SqlPasswordCredentialRepository)

    @property
    def refresh_tokens(self) -> RefreshTokenRepository:
        return self.repo(SqlRefreshTokenRepository)

    async def get_user(self, user_id: uuid.UUID) -> UserDTO | None:
        return await get_user(self, user_id)


get_uow = uow_dependency(LoginUnitOfWork)
