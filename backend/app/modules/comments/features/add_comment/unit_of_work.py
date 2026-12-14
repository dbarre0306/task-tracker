import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.comments.domain.repositories import CommentRepository
from app.modules.comments.persistence.repositories import SqlCommentRepository
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.tasks.features.find_task.local_endpoint import TaskDTO, find_task
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency


class AddCommentUnitOfWork(AuthUnitOfWork):
    @property
    def comments(self) -> CommentRepository:
        return self.repo(SqlCommentRepository)

    async def find_task(self, task_id: uuid.UUID) -> TaskDTO | None:
        return await find_task(self, task_id)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)

    async def record_entry(
        self,
        *,
        team_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID,
        changes: dict[str, Any],
    ) -> None:
        await record_entry(
            self,
            team_id=team_id,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changes=changes,
        )

    async def enqueue_event(self, team_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        await enqueue(self, team_id=team_id, event=event, payload=payload)


get_uow = uow_dependency(AddCommentUnitOfWork)
