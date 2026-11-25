from dataclasses import dataclass

from app.modules.auth.features.create_password_credential.local_endpoint import (
    create_password_credential,
)
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork
from app.modules.users.features.create_user.local_endpoint import create_user
from app.modules.users.features.get_user_by_email.local_endpoint import (
    UserDTO,
    get_user_by_email,
)
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.values import Email


@dataclass(frozen=True)
class Register:
    email: str
    password: str
    full_name: str


async def handle(cmd: Register, uow: RegisterUnitOfWork) -> UserDTO:
    email = Email.parse(cmd.email)
    if await get_user_by_email(uow, email.value) is not None:
        raise DomainValidationError("email_taken", "That email address is already registered.")
    user = await create_user(uow, email.value, cmd.full_name)
    await create_password_credential(uow, user.id, email.value, cmd.password)
    return user
