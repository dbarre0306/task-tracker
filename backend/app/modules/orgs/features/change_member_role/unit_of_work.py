import uuid

from app.modules.orgs.domain.repositories import MembershipRepository
from app.modules.orgs.persistence.repositories import SqlMembershipRepository
from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class ChangeMemberRoleUnitOfWork(UnitOfWork):
    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)

    async def get_user(self, user_id: uuid.UUID) -> UserDTO | None:
        return await get_user(self, user_id)


get_uow = uow_dependency(ChangeMemberRoleUnitOfWork)
