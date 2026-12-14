from app.modules.workspaces.domain.repositories import WorkspaceRepository
from app.modules.workspaces.persistence.repositories import SqlWorkspaceRepository
from app.persistence.unit_of_work import UnitOfWork


class LockWorkspaceUnitOfWork(UnitOfWork):
    @property
    def workspaces(self) -> WorkspaceRepository:
        return self.repo(SqlWorkspaceRepository)
