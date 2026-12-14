from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.teams.list_candidates.model import CandidateListQuery
from app.queries.teams.list_candidates.query import SqlCandidateListQuery


class ListCandidatesUnitOfWork(AuthUnitOfWork):
    @property
    def candidate_list(self) -> CandidateListQuery:
        return self.repo(SqlCandidateListQuery)


get_uow = uow_dependency(ListCandidatesUnitOfWork)
