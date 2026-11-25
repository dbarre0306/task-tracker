from app.modules.users.features.get_user_by_email.handler import (
    GetUserByEmail,
    GetUserByEmailHandler,
)
from app.modules.users.features.get_user_by_email.unit_of_work import GetUserByEmailUnitOfWork
from app.modules.users.shared.dto import UserDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["UserDTO", "get_user_by_email"]


async def get_user_by_email(uow: UnitOfWork, email: str) -> UserDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    user = await GetUserByEmailHandler(uow.derive(GetUserByEmailUnitOfWork)).handle(
        GetUserByEmail(email)
    )
    return UserDTO.model_validate(user) if user is not None else None
