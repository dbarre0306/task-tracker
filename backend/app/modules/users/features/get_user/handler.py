import uuid
from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.get_user.unit_of_work import GetUserUnitOfWork


@dataclass(frozen=True)
class GetUser:
    user_id: uuid.UUID


async def handle(cmd: GetUser, uow: GetUserUnitOfWork) -> User | None:
    return await uow.users.get(cmd.user_id)
