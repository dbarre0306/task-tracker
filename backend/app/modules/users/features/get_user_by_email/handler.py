from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.get_user_by_email.unit_of_work import GetUserByEmailUnitOfWork


@dataclass(frozen=True)
class GetUserByEmail:
    email: str


async def handle(cmd: GetUserByEmail, uow: GetUserByEmailUnitOfWork) -> User | None:
    return await uow.users.get_by_email(cmd.email)
