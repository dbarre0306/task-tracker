from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.create_user.unit_of_work import CreateUserUnitOfWork


@dataclass(frozen=True)
class CreateUser:
    email: str  # already normalized by the caller
    full_name: str


async def handle(cmd: CreateUser, uow: CreateUserUnitOfWork) -> User:
    user = User(email=cmd.email, full_name=cmd.full_name)
    uow.users.add(user)
    return user
