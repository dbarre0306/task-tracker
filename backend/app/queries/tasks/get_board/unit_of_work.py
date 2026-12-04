import uuid

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.tasks.get_board.model import BoardQuery
from app.queries.tasks.get_board.query import SqlBoardQuery


class GetBoardUnitOfWork(AuthUnitOfWork):
    @property
    def board(self) -> BoardQuery:
        return self.repo(SqlBoardQuery)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)


get_uow = uow_dependency(GetBoardUnitOfWork)
