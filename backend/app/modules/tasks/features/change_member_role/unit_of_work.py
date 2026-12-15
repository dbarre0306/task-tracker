import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.projects.features.list_project_ids.local_endpoint import list_project_ids
from app.modules.tasks.domain.repositories import TaskRepository
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.teams.features.change_member_role.local_endpoint import (
    RoleChangeDTO,
    change_member_role,
)
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.shared.domain.permissions import Role


class ChangeMemberRoleUnitOfWork(AuthUnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    async def change_member_role(
        self, team_id: uuid.UUID, user_id: uuid.UUID, role: Role, actor_id: uuid.UUID
    ) -> RoleChangeDTO:
        return await change_member_role(
            self, team_id=team_id, user_id=user_id, role=role, actor_id=actor_id
        )

    async def list_project_ids(self, team_id: uuid.UUID) -> list[uuid.UUID]:
        return await list_project_ids(self, team_id)

    async def enqueue_event(self, team_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        await enqueue(self, team_id=team_id, event=event, payload=payload)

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


get_uow = uow_dependency(ChangeMemberRoleUnitOfWork)
