import uuid

from app.modules.users.domain.repositories import UserRepository
from app.modules.users.persistence.repository import SqlUserRepository
from app.modules.workspaces.features.get_workspace.local_endpoint import (
    WorkspaceDTO,
    get_workspace,
)
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class MeUnitOfWork(UnitOfWork):
    @property
    def users(self) -> UserRepository:
        return self.repo(SqlUserRepository)

    async def get_workspace(self, workspace_id: uuid.UUID) -> WorkspaceDTO | None:
        return await get_workspace(self, workspace_id)


get_uow = uow_dependency(MeUnitOfWork)
