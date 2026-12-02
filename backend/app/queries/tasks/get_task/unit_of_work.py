import uuid

from app.modules.orgs.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO, find_project
from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.queries.tasks.get_task.model import TaskDetailQuery
from app.queries.tasks.get_task.query import SqlTaskDetailQuery


class OrgMemberships:
    """The `memberships.get(user_id, org_id)` lookup that `authorize` expects, backed by orgs."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> MembershipDTO | None:
        return await get_membership(self._uow, user_id, org_id)


class GetTaskUnitOfWork(UnitOfWork):
    @property
    def task_detail(self) -> TaskDetailQuery:
        return self.repo(SqlTaskDetailQuery)

    @property
    def memberships(self) -> OrgMemberships:
        return OrgMemberships(self)

    async def find_project(self, project_id: uuid.UUID) -> ProjectDTO | None:
        return await find_project(self, project_id)


get_uow = uow_dependency(GetTaskUnitOfWork)
