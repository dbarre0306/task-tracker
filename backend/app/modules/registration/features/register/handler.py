from dataclasses import dataclass

from app.modules.registration.features.register.ports import RegisterUoW
from app.modules.users.api import UserInfo
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.values import Email


@dataclass(frozen=True)
class Register:
    email: str
    password: str
    full_name: str


async def handle(cmd: Register, uow: RegisterUoW) -> UserInfo:
    email = Email.parse(cmd.email)
    if await uow.users.get_by_email(email.value) is not None:
        raise DomainValidationError("email_taken", "That email address is already registered.")
    user = await uow.users.create(email.value, cmd.full_name)
    await uow.auth.create_password_credential(user.id, email.value, cmd.password)
    return user
