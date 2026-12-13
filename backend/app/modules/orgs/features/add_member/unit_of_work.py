import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.orgs.domain.repositories import MembershipRepository, OrganizationRepository
from app.modules.orgs.persistence.repositories import (
    SqlMembershipRepository,
    SqlOrganizationRepository,
)
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO, get_user_by_email
from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency


class AddMemberUnitOfWork(AuthUnitOfWork):
    @property
    def organizations(self) -> OrganizationRepository:
        return self.repo(SqlOrganizationRepository)

    @property
    def memberships(self) -> MembershipRepository:
        return self.repo(SqlMembershipRepository)

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return await get_user_by_email(self, email)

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


get_uow = uow_dependency(AddMemberUnitOfWork)
