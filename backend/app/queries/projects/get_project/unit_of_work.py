import uuid

from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.queries.projects.get_project.model import ProjectDetailQuery
from app.queries.projects.get_project.query import SqlProjectDetailQuery


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class GetProjectUnitOfWork(UnitOfWork):
    @property
    def project_detail(self) -> ProjectDetailQuery:
        return self.repo(SqlProjectDetailQuery)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)


get_uow = uow_dependency(GetProjectUnitOfWork)
