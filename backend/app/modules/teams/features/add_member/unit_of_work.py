import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.teams.domain.repositories import MembershipRepository, TeamRepository
from app.modules.teams.persistence.repositories import (
    SqlMembershipRepository,
    SqlTeamRepository,
)
from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency


class AddMemberUnitOfWork(AuthUnitOfWork):
    @property
    def teams(self) -> TeamRepository:
        return self.repo(SqlTeamRepository)

    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)

    async def get_user(self, user_id: uuid.UUID) -> UserDTO | None:
        return await get_user(self, user_id)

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


get_uow = uow_dependency(AddMemberUnitOfWork)
