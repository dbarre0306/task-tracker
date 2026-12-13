import uuid
from dataclasses import dataclass

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.features.create_password_credential.unit_of_work import (
    CreatePasswordCredentialUnitOfWork,
)
from app.shared.security import hash_password


@dataclass(frozen=True)
class Login:
    user_id: uuid.UUID
    email: str


@dataclass(frozen=True)
class CreatePasswordCredentials:
    logins: list[Login]
    password: str


async def handle(cmd: CreatePasswordCredentials, uow: CreatePasswordCredentialUnitOfWork) -> None:
    """Give each login a credential for the password, hashed once: a new workspace's teammates
    all share its owner's password, and hashing is deliberately slow."""
    password_hash = hash_password(cmd.password)
    for login in cmd.logins:
        uow.credentials.add(PasswordCredential(login.user_id, login.email, password_hash))
