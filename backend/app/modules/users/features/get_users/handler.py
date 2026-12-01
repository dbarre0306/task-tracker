import uuid
from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.get_users.unit_of_work import GetUsersUnitOfWork


@dataclass(frozen=True)
class GetUsers:
    user_ids: list[uuid.UUID]


async def handle(cmd: GetUsers, uow: GetUsersUnitOfWork) -> list[User]:
    """The users that exist among `cmd.user_ids`; unknown ids are skipped."""
    if not cmd.user_ids:
        return []
    return await uow.users.get_many(cmd.user_ids)
