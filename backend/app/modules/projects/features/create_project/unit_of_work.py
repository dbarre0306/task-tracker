import uuid

from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.modules.projects.domain.repositories import ProjectRepository
from app.modules.projects.persistence.repositories import SqlProjectRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class CreateProjectUnitOfWork(UnitOfWork):
    @property
    def projects(self) -> ProjectRepository:
        return self.repo(SqlProjectRepository)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)


get_uow = uow_dependency(CreateProjectUnitOfWork)
