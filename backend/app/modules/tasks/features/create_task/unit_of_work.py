import uuid
from typing import Any

from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.modules.projects.features.allocate_task_number.local_endpoint import (
    allocate_task_number,
)
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.modules.tasks.domain.repositories import TaskRepository
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.webhooks.features.enqueue.local_endpoint import enqueue
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class CreateTaskUnitOfWork(UnitOfWork):
    @property
    def tasks(self) -> TaskRepository:
        return self.repo(SqlTaskRepository)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)

    async def allocate_task_number(self, project_id: uuid.UUID) -> int:
        return await allocate_task_number(self, project_id)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)

    async def enqueue_event(self, org_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        await enqueue(self, org_id=org_id, event=event, payload=payload)


get_uow = uow_dependency(CreateTaskUnitOfWork)
