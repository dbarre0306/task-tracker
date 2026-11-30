from app.modules.orgs.domain.repositories import MembershipRepository
from app.modules.orgs.persistence.repositories import SqlMembershipRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class RemoveMemberUnitOfWork(UnitOfWork):
    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)


get_uow = uow_dependency(RemoveMemberUnitOfWork)
