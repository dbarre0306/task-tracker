import uuid

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.tasks.features.find_task.local_endpoint import TaskDTO, find_task
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.comments.list_comments.model import CommentListQuery
from app.queries.comments.list_comments.query import SqlCommentListQuery


class ListCommentsUnitOfWork(AuthUnitOfWork):
    @property
    def comment_list(self) -> CommentListQuery:
        return self.repo(SqlCommentListQuery)

    async def find_task(self, task_id: uuid.UUID) -> TaskDTO | None:
        return await find_task(self, task_id)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)


get_uow = uow_dependency(ListCommentsUnitOfWork)
