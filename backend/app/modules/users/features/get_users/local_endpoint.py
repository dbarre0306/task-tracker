import uuid

from app.modules.users.features.get_users.handler import GetUsers, GetUsersHandler
from app.modules.users.features.get_users.unit_of_work import GetUsersUnitOfWork
from app.modules.users.shared.dto import UserDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["UserDTO", "get_users"]


async def get_users(uow: UnitOfWork, user_ids: list[uuid.UUID]) -> list[UserDTO]:
    """The users that exist among `user_ids` (unknown ids are skipped, order is unspecified).

    Call from another module with the caller's unit of work; never commits.
    """
    users = await GetUsersHandler(uow.derive(GetUsersUnitOfWork)).handle(GetUsers(user_ids))
    return [UserDTO.model_validate(u) for u in users]
