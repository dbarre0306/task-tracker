import uuid

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.tasks.list_tasks.model import TaskListQuery
from app.queries.tasks.list_tasks.query import SqlTaskListQuery


class ListTasksUnitOfWork(AuthUnitOfWork):
    @property
    def task_list(self) -> TaskListQuery:
        return self.repo(SqlTaskListQuery)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)


get_uow = uow_dependency(ListTasksUnitOfWork)
