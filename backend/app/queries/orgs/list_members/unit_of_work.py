from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.orgs.list_members.model import MemberListQuery
from app.queries.orgs.list_members.query import SqlMemberListQuery


class ListMembersUnitOfWork(AuthUnitOfWork):
    @property
    def member_list(self) -> MemberListQuery:
        return self.repo(SqlMemberListQuery)


get_uow = uow_dependency(ListMembersUnitOfWork)
