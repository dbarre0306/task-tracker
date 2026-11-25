import uuid

from app.modules.auth.features.create_password_credential.handler import (
    CreatePasswordCredential,
    CreatePasswordCredentialHandler,
)
from app.modules.auth.features.create_password_credential.unit_of_work import (
    CreatePasswordCredentialUnitOfWork,
)
from app.persistence.unit_of_work import UnitOfWork


async def create_password_credential(
    uow: UnitOfWork, user_id: uuid.UUID, email: str, password: str
) -> None:
    """Hash `password` and add a credential in the caller's transaction; flushes, never commits."""
    await CreatePasswordCredentialHandler(uow.derive(CreatePasswordCredentialUnitOfWork)).handle(
        CreatePasswordCredential(user_id, email, password)
    )
    await uow.flush()
