import uuid

from app.modules.projects.features.allocate_task_number.local_endpoint import (
    allocate_task_number,
)
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.tags.features.find_tags.local_endpoint import TagDTO, find_tags
from app.modules.tasks.domain.repositories import TaskRepository
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.persistence.authorization import AuthUnitOfWork


class CreateSampleTasksUnitOfWork(AuthUnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    async def allocate_task_number(self, project_id: uuid.UUID) -> int:
        return await allocate_task_number(self, project_id)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)

    async def find_tags(self, team_id: uuid.UUID, tag_ids: frozenset[uuid.UUID]) -> list[TagDTO]:
        return await find_tags(self, team_id, tag_ids)
