import uuid
from dataclasses import dataclass

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.features.create_password_credential.ports import CreatePasswordCredentialUoW
from app.shared.security import hash_password


@dataclass(frozen=True)
class CreatePasswordCredential:
    user_id: uuid.UUID
    email: str
    password: str


class CreatePasswordCredentialHandler:
    def __init__(self, uow: CreatePasswordCredentialUoW) -> None:
        self._uow = uow

    async def handle(self, cmd: CreatePasswordCredential) -> None:
        credential = PasswordCredential(cmd.user_id, cmd.email, hash_password(cmd.password))
        self._uow.password_credentials.add(credential)
