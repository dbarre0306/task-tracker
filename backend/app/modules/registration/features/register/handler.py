from dataclasses import dataclass

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.registration.features.register.ports import RegisterUoW
from app.modules.users.domain.user import User
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.values import Email
from app.shared.security import hash_password


@dataclass(frozen=True)
class Register:
    email: str
    password: str
    full_name: str


async def handle(cmd: Register, uow: RegisterUoW) -> User:
    email = Email.parse(cmd.email)
    if await uow.users.get_by_email(email.value) is not None:
        raise DomainValidationError("email_taken", "That email address is already registered.")
    user = User.create(email, cmd.full_name)
    uow.users.add(user)
    await uow.flush()  # the credential references users.id
    uow.password_credentials.add(
        PasswordCredential.create(user.id, email, hash_password(cmd.password))
    )
    await uow.commit()
    return user
