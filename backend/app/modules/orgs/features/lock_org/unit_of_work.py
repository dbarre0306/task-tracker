from app.modules.orgs.domain.repositories import OrganizationRepository
from app.modules.orgs.persistence.repositories import SqlOrganizationRepository
from app.persistence.unit_of_work import UnitOfWork


class LockOrgUnitOfWork(UnitOfWork):
    @property
    def orgs(self) -> OrganizationRepository:
        return self.repo(SqlOrganizationRepository)
