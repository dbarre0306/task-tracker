import uuid

from app.modules.orgs.domain.repositories import MembershipRepository
from app.modules.orgs.persistence.repositories import SqlMembershipRepository
from app.modules.users.features.get_users.local_endpoint import UserDTO, get_users
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class ListMembersUnitOfWork(UnitOfWork):
    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)

    async def get_users(self, user_ids: list[uuid.UUID]) -> list[UserDTO]:
        return await get_users(self, user_ids)


get_uow = uow_dependency(ListMembersUnitOfWork)
