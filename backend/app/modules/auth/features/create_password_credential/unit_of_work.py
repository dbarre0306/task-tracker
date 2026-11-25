from app.modules.auth.domain.repositories import PasswordCredentialRepository
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class CreatePasswordCredentialUnitOfWork(UnitOfWork):
    @property
    def credentials(self) -> PasswordCredentialRepository:
        return self.repo(SqlPasswordCredentialRepository)


get_uow = uow_dependency(CreatePasswordCredentialUnitOfWork)
