from app.modules.users.features.create_user.handler import CreateUser, CreateUserHandler
from app.modules.users.features.create_user.unit_of_work import CreateUserUnitOfWork
from app.modules.users.shared.dto import UserDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["UserDTO", "create_user"]


async def create_user(uow: UnitOfWork, email: str, full_name: str) -> UserDTO:
    """Add and flush a user in the caller's transaction; never commits. `email` must already be
    normalized by the caller."""
    user = await CreateUserHandler(uow.derive(CreateUserUnitOfWork)).handle(
        CreateUser(email, full_name)
    )
    await uow.flush()  # a following insert (e.g. a credential) must see the row
    return UserDTO.model_validate(user)
