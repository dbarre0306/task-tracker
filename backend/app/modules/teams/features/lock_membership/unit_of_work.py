from app.modules.teams.domain.repositories import MembershipRepository
from app.modules.teams.persistence.repositories import SqlMembershipRepository
from app.persistence.unit_of_work import UnitOfWork


class LockMembershipUnitOfWork(UnitOfWork):
    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)
