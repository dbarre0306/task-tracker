from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.orgs.get_org.model import OrgDetailQuery
from app.queries.orgs.get_org.query import SqlOrgDetailQuery


class GetOrgUnitOfWork(AuthUnitOfWork):
    @property
    def org_detail(self) -> OrgDetailQuery:
        return self.repo(SqlOrgDetailQuery)


get_uow = uow_dependency(GetOrgUnitOfWork)
