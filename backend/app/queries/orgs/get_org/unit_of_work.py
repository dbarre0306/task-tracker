import uuid

from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.queries.orgs.get_org.model import OrgDetailQuery
from app.queries.orgs.get_org.query import SqlOrgDetailQuery


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class GetOrgUnitOfWork(UnitOfWork):
    @property
    def org_detail(self) -> OrgDetailQuery:
        return self.repo(SqlOrgDetailQuery)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)


get_uow = uow_dependency(GetOrgUnitOfWork)
