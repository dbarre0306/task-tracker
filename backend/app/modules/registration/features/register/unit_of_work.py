import uuid

from app.modules.auth.features.create_password_credential.local_endpoint import (
    create_password_credential,
)
from app.modules.users.features.create_user.local_endpoint import create_user
from app.modules.users.features.get_user_by_email.local_endpoint import (
    UserDTO,
    get_user_by_email,
)
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class RegisterUnitOfWork(UnitOfWork):
    """Registration owns no repositories: it only calls other modules' local endpoints."""

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return await get_user_by_email(self, email)

    async def create_user(self, email: str, full_name: str) -> UserDTO:
        return await create_user(self, email, full_name)

    async def create_password_credential(
        self, user_id: uuid.UUID, email: str, password: str
    ) -> None:
        await create_password_credential(self, user_id, email, password)


get_uow = uow_dependency(RegisterUnitOfWork)
