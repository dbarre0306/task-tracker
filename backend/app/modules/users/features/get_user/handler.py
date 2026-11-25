import uuid
from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.get_user.unit_of_work import GetUserUnitOfWork


@dataclass(frozen=True)
class GetUser:
    user_id: uuid.UUID


class GetUserHandler:
    def __init__(self, uow: GetUserUnitOfWork) -> None:
        self._uow = uow

    async def handle(self, cmd: GetUser) -> User | None:
        return await self._uow.users.get(cmd.user_id)
