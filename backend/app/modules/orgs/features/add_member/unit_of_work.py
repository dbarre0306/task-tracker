from app.modules.orgs.domain.repositories import MembershipRepository
from app.modules.orgs.persistence.repositories import SqlMembershipRepository
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO, get_user_by_email
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class AddMemberUnitOfWork(UnitOfWork):
    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return await get_user_by_email(self, email)


get_uow = uow_dependency(AddMemberUnitOfWork)
