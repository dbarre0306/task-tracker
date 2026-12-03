import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.projects.features.allocate_task_number.local_endpoint import (
    allocate_task_number,
)
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.tasks.domain.repositories import OrgRoles, TaskRepository
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.authorization import AuthUnitOfWork, SqlOrgRoles
from app.persistence.unit_of_work import uow_dependency


class CreateTaskUnitOfWork(AuthUnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    @property
    def org_roles(self) -> OrgRoles:
        """The assignee's role in the org, to check they may work on tasks."""
        return self.repo(SqlOrgRoles)

    async def allocate_task_number(self, project_id: uuid.UUID) -> int:
        return await allocate_task_number(self, project_id)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)

    async def enqueue_event(self, org_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        await enqueue(self, org_id=org_id, event=event, payload=payload)

    async def record_entry(
        self,
        *,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID,
        changes: dict[str, Any],
    ) -> None:
        await record_entry(
            self,
            org_id=org_id,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changes=changes,
        )


get_uow = uow_dependency(CreateTaskUnitOfWork)
