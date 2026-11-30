from app.modules.orgs.domain.repositories import MembershipRepository, OrganizationRepository
from app.modules.orgs.persistence.repositories import (
    SqlMembershipRepository,
    SqlOrganizationRepository,
)
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class CreateOrgUnitOfWork(UnitOfWork):
    @property
    def organizations(self) -> OrganizationRepository:
        return self.repo(SqlOrganizationRepository)

    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)


get_uow = uow_dependency(CreateOrgUnitOfWork)
