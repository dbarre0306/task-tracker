import uuid

from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.tasks.domain.repositories import TaskRepository
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.users.features.get_users.local_endpoint import UserDTO, get_users
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class ListTasksUnitOfWork(UnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)

    async def get_users(self, user_ids: list[uuid.UUID]) -> list[UserDTO]:
        return await get_users(self, user_ids)


get_uow = uow_dependency(ListTasksUnitOfWork)
