from app.modules.auth.domain.repositories import RefreshTokenRepository
from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class RefreshUnitOfWork(UnitOfWork):
    @property
    def refresh_tokens(self) -> RefreshTokenRepository:
        return self.repo(SqlRefreshTokenRepository)


get_uow = uow_dependency(RefreshUnitOfWork)
