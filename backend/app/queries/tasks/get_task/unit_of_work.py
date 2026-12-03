import uuid

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.tasks.get_task.model import TaskDetailQuery
from app.queries.tasks.get_task.query import SqlTaskDetailQuery


class GetTaskUnitOfWork(AuthUnitOfWork):
    @property
    def task_detail(self) -> TaskDetailQuery:
        return self.repo(SqlTaskDetailQuery)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)


get_uow = uow_dependency(GetTaskUnitOfWork)
