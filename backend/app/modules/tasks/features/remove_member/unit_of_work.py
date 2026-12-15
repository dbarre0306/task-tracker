import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.projects.features.list_project_ids.local_endpoint import list_project_ids
from app.modules.tasks.domain.repositories import TaskRepository
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.teams.features.remove_member.local_endpoint import remove_member
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency


class RemoveMemberUnitOfWork(AuthUnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    async def remove_member(
        self, team_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID
    ) -> None:
        await remove_member(self, team_id=team_id, user_id=user_id, actor_id=actor_id)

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


get_uow = uow_dependency(RemoveMemberUnitOfWork)
