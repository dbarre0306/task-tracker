from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.create_user.unit_of_work import CreateUserUnitOfWork


@dataclass(frozen=True)
class CreateUser:
    email: str  # already normalized by the caller
    full_name: str


class CreateUserHandler:
    def __init__(self, uow: CreateUserUnitOfWork) -> None:
        self._uow = uow

    async def handle(self, cmd: CreateUser) -> User:
        user = User(email=cmd.email, full_name=cmd.full_name)
        self._uow.users.add(user)
        return user
