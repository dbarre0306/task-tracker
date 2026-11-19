from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.get_user_by_email.ports import GetUserByEmailUoW


@dataclass(frozen=True)
class GetUserByEmail:
    email: str


class GetUserByEmailHandler:
    def __init__(self, uow: GetUserByEmailUoW) -> None:
        self._uow = uow

    async def handle(self, cmd: GetUserByEmail) -> User | None:
        return await self._uow.users.get_by_email(cmd.email)
