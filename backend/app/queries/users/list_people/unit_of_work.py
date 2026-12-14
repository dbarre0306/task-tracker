from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.queries.users.list_people.model import PeopleQuery
from app.queries.users.list_people.query import SqlPeopleQuery


class ListPeopleUnitOfWork(UnitOfWork):
    @property
    def people(self) -> PeopleQuery:
        return self.repo(SqlPeopleQuery)


get_uow = uow_dependency(ListPeopleUnitOfWork)
