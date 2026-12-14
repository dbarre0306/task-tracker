import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.projects.domain.repositories import ProjectRepository
from app.modules.projects.persistence.repositories import SqlProjectRepository
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency


class CreateProjectUnitOfWork(AuthUnitOfWork):
    @property
    def projects(self) -> ProjectRepository:
        return self.repo(SqlProjectRepository)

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


get_uow = uow_dependency(CreateProjectUnitOfWork)
