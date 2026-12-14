import uuid

from app.modules.auth.features.copy_password_credential.handler import (
    CopyPasswordCredential,
    handle,
)
from app.modules.auth.features.copy_password_credential.unit_of_work import (
    CopyPasswordCredentialUnitOfWork,
)
from app.persistence.unit_of_work import UnitOfWork


async def copy_password_credential(
    uow: UnitOfWork, from_user_id: uuid.UUID, to_user_id: uuid.UUID, to_email: str
) -> None:
    """Let `to_user_id` sign in as `to_email` with `from_user_id`'s password, in the caller's
    transaction; flushes, never commits. Adds nothing if `from_user_id` has no password."""
    cmd = CopyPasswordCredential(from_user_id, to_user_id, to_email)
    await handle(cmd, uow.derive(CopyPasswordCredentialUnitOfWork))
    await uow.flush()
