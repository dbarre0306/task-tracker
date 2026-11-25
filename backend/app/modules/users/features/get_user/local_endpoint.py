import uuid

from app.modules.users.features.get_user.handler import GetUser, GetUserHandler
from app.modules.users.features.get_user.unit_of_work import GetUserUnitOfWork
from app.modules.users.shared.dto import UserDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["UserDTO", "get_user"]


async def get_user(uow: UnitOfWork, user_id: uuid.UUID) -> UserDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    user = await GetUserHandler(uow.derive(GetUserUnitOfWork)).handle(GetUser(user_id))
    return UserDTO.model_validate(user) if user is not None else None
