from dataclasses import dataclass

from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.values import Email


@dataclass(frozen=True)
class Register:
    email: str
    password: str
    full_name: str


async def handle(cmd: Register, uow: RegisterUnitOfWork) -> UserDTO:
    email = Email.parse(cmd.email)
    if await uow.get_user_by_email(email.value) is not None:
        raise DomainValidationError("email_taken", "That email address is already registered.")
    user = await uow.create_user(email.value, cmd.full_name)
    await uow.create_password_credential(user.id, email.value, cmd.password)
    return user
