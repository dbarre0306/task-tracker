import uuid
from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.get_users.unit_of_work import GetUsersUnitOfWork


@dataclass(frozen=True)
class GetUsers:
    user_ids: list[uuid.UUID]


class GetUsersHandler:
    def __init__(self, uow: GetUsersUnitOfWork) -> None:
        self._uow = uow

    async def handle(self, cmd: GetUsers) -> list[User]:
        """The users that exist among `cmd.user_ids`; unknown ids are skipped."""
        if not cmd.user_ids:
            return []
        return await self._uow.users.get_many(cmd.user_ids)
