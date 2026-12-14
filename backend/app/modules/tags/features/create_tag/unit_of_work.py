import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.tags.domain.repositories import TagRepository
from app.modules.tags.persistence.repositories import SqlTagRepository
from app.modules.teams.features.lock_team.local_endpoint import lock_team
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency


class CreateTagUnitOfWork(AuthUnitOfWork):
    @property
    def tags(self) -> TagRepository:
        return self.repo(SqlTagRepository)

    async def lock_team(self, team_id: uuid.UUID) -> None:
        await lock_team(self, team_id)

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


get_uow = uow_dependency(CreateTagUnitOfWork)
