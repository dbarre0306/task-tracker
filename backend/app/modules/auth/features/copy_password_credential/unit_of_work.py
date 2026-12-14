from app.modules.auth.domain.repositories import PasswordCredentialRepository
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.persistence.unit_of_work import UnitOfWork


class CopyPasswordCredentialUnitOfWork(UnitOfWork):
    @property
    def credentials(self) -> PasswordCredentialRepository:
        return self.repo(SqlPasswordCredentialRepository)
