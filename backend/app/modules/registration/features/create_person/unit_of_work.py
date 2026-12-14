import uuid

from app.modules.auth.features.copy_password_credential.local_endpoint import (
    copy_password_credential,
)
from app.modules.teams.features.owns_a_team.local_endpoint import owns_a_team
from app.modules.users.features.count_users.local_endpoint import count_users
from app.modules.users.features.create_user.local_endpoint import create_user
from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user
from app.modules.users.features.get_user_by_email.local_endpoint import get_user_by_email
from app.modules.workspaces.features.lock_workspace.local_endpoint import (
    WorkspaceDTO,
    lock_workspace,
)
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class CreatePersonUnitOfWork(UnitOfWork):
    """Owns no repositories: it only calls other modules' local endpoints."""

    async def get_user(self, user_id: uuid.UUID) -> UserDTO | None:
        return await get_user(self, user_id)

    async def owns_a_team(self, user_id: uuid.UUID) -> bool:
        return await owns_a_team(self, user_id)

    async def lock_workspace(self, workspace_id: uuid.UUID) -> WorkspaceDTO | None:
        return await lock_workspace(self, workspace_id)

    async def count_users(self, workspace_id: uuid.UUID) -> int:
        return await count_users(self, workspace_id)

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return await get_user_by_email(self, email)

    async def create_user(self, email: str, full_name: str, workspace_id: uuid.UUID) -> UserDTO:
        return await create_user(self, email, full_name, workspace_id)

    async def copy_password_credential(
        self, from_user_id: uuid.UUID, to_user_id: uuid.UUID, to_email: str
    ) -> None:
        await copy_password_credential(self, from_user_id, to_user_id, to_email)


get_uow = uow_dependency(CreatePersonUnitOfWork)
