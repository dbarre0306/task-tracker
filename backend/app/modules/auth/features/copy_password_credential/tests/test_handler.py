import uuid

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.features.copy_password_credential import handler
from app.modules.auth.features.copy_password_credential.handler import CopyPasswordCredential
from app.modules.auth.features.copy_password_credential.unit_of_work import (
    CopyPasswordCredentialUnitOfWork,
)
from tests.helpers.uow import fake_uow


class FakeCredentials:
    def __init__(self, *existing: PasswordCredential) -> None:
        self.rows = list(existing)

    async def get_by_user_id(self, user_id: uuid.UUID) -> PasswordCredential | None:
        return next((c for c in self.rows if c.user_id == user_id), None)

    def add(self, credential: PasswordCredential) -> None:
        self.rows.append(credential)


async def test_the_new_login_gets_the_same_hash() -> None:
    source = PasswordCredential(uuid.uuid4(), "dbarre@blueharbor.test", "hash-of-secret")
    credentials, new_id = FakeCredentials(source), uuid.uuid4()
    uow = fake_uow(CopyPasswordCredentialUnitOfWork, credentials=credentials)

    cmd = CopyPasswordCredential(source.user_id, new_id, "jsmith@blueharbor.test")
    await handler.handle(cmd, uow)

    copy = credentials.rows[-1]
    assert (copy.user_id, copy.email, copy.password_hash) == (
        new_id,
        "jsmith@blueharbor.test",
        "hash-of-secret",
    )
    assert copy.id != source.id


async def test_no_source_credential_adds_nothing() -> None:
    credentials = FakeCredentials()
    uow = fake_uow(CopyPasswordCredentialUnitOfWork, credentials=credentials)

    cmd = CopyPasswordCredential(uuid.uuid4(), uuid.uuid4(), "x@y.test")
    await handler.handle(cmd, uow)
    assert credentials.rows == []
