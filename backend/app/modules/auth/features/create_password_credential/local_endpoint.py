import uuid

from app.modules.auth.features.create_password_credential.handler import (
    CreatePasswordCredentials,
    Login,
    handle,
)
from app.modules.auth.features.create_password_credential.unit_of_work import (
    CreatePasswordCredentialUnitOfWork,
)
from app.persistence.unit_of_work import UnitOfWork


async def create_password_credentials(
    uow: UnitOfWork, logins: list[tuple[uuid.UUID, str]], password: str
) -> None:
    """Let each (user id, email) sign in with `password`, hashed, in the caller's transaction;
    flushes, never commits."""
    cmd = CreatePasswordCredentials([Login(user_id, email) for user_id, email in logins], password)
    await handle(cmd, uow.derive(CreatePasswordCredentialUnitOfWork))
    await uow.flush()
