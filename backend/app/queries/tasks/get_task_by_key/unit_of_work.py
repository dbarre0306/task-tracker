import uuid

from app.modules.projects.features.find_project_by_key.local_endpoint import (
    ProjectDTO,
    find_project_by_key,
)
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.tasks.get_task_by_key.model import TaskDetailQuery
from app.queries.tasks.get_task_by_key.query import SqlTaskDetailQuery


class GetTaskByKeyUnitOfWork(AuthUnitOfWork):
    @property
    def task_detail(self) -> TaskDetailQuery:
        return self.repo(SqlTaskDetailQuery)

    async def find_project_by_key(self, team_id: uuid.UUID, key: str) -> ProjectDTO | None:
        return await find_project_by_key(self, team_id, key)


get_uow = uow_dependency(GetTaskByKeyUnitOfWork)
