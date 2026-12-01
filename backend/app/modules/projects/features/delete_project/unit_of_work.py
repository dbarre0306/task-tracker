import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.modules.projects.domain.repositories import ProjectRepository
from app.modules.projects.persistence.repositories import SqlProjectRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class DeleteProjectUnitOfWork(UnitOfWork):
    @property
    def projects(self) -> ProjectRepository:
        return self.repo(SqlProjectRepository)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)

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


get_uow = uow_dependency(DeleteProjectUnitOfWork)
