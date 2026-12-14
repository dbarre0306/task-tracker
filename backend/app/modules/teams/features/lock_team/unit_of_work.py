from app.modules.teams.domain.repositories import TeamRepository
from app.modules.teams.persistence.repositories import SqlTeamRepository
from app.persistence.unit_of_work import UnitOfWork


class LockTeamUnitOfWork(UnitOfWork):
    @property
    def teams(self) -> TeamRepository:
        return self.repo(SqlTeamRepository)
