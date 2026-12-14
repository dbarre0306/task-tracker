import uuid
from typing import Any

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.projects.features.list_project_ids.local_endpoint import list_project_ids
from app.modules.projects.features.lock_project.local_endpoint import lock_project
from app.modules.tasks.domain.repositories import TaskRepository, TeamRoles
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.teams.features.lock_membership.local_endpoint import (
    MembershipDTO,
    lock_membership,
)
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.authorization import AuthUnitOfWork, SqlTeamRoles
from app.persistence.unit_of_work import uow_dependency


class UpdateTaskUnitOfWork(AuthUnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    @property
    def team_roles(self) -> TeamRoles:
        """The new assignee's role in the team, to check they may work on tasks."""
        return self.repo(SqlTeamRoles)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)

    async def lock_project(self, project_id: uuid.UUID) -> None:
        await lock_project(self, project_id)

    async def lock_membership(self, user_id: uuid.UUID, team_id: uuid.UUID) -> MembershipDTO | None:
        return await lock_membership(self, user_id, team_id)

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


get_uow = uow_dependency(UpdateTaskUnitOfWork)
