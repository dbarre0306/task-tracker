from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.teams.get_team.model import TeamDetailQuery
from app.queries.teams.get_team.query import SqlTeamDetailQuery


class GetTeamUnitOfWork(AuthUnitOfWork):
    @property
    def team_detail(self) -> TeamDetailQuery:
        return self.repo(SqlTeamDetailQuery)


get_uow = uow_dependency(GetTeamUnitOfWork)
