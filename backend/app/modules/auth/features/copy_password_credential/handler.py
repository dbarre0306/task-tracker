import uuid
from dataclasses import dataclass

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.features.copy_password_credential.unit_of_work import (
    CopyPasswordCredentialUnitOfWork,
)


@dataclass(frozen=True)
class CopyPasswordCredential:
    from_user_id: uuid.UUID
    to_user_id: uuid.UUID
    to_email: str


async def handle(cmd: CopyPasswordCredential, uow: CopyPasswordCredentialUnitOfWork) -> None:
    """Let the new login sign in with the same password as `from_user_id`, by copying the hash
    (the password itself is never known). Adds nothing if they have no credential.

    A workspace's people all share one password, so someone created by a colleague gets theirs.
    """
    source = await uow.credentials.get_by_user_id(cmd.from_user_id)
    if source is None:
        return
    uow.credentials.add(PasswordCredential(cmd.to_user_id, cmd.to_email, source.password_hash))
