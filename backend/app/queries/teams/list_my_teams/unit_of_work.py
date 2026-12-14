from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.queries.teams.list_my_teams.model import MyTeamsQuery
from app.queries.teams.list_my_teams.query import SqlMyTeamsQuery


class ListMyTeamsUnitOfWork(UnitOfWork):
    @property
    def my_teams(self) -> MyTeamsQuery:
        return self.repo(SqlMyTeamsQuery)


get_uow = uow_dependency(ListMyTeamsUnitOfWork)
