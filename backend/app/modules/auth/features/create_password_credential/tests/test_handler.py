import uuid

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.features.create_password_credential.handler import (
    CreatePasswordCredential,
    CreatePasswordCredentialHandler,
)
from app.modules.auth.features.create_password_credential.unit_of_work import (
    CreatePasswordCredentialUnitOfWork,
)
from tests.helpers.uow import fake_uow


class FakeCredentials:
    def __init__(self) -> None:
        self.added: list[PasswordCredential] = []

    def add(self, credential: PasswordCredential) -> None:
        self.added.append(credential)


async def test_stores_an_argon2_hash_never_the_password() -> None:
    credentials = FakeCredentials()
    uow = fake_uow(CreatePasswordCredentialUnitOfWork, credentials=credentials)
    user_id = uuid.uuid4()

    await CreatePasswordCredentialHandler(uow).handle(
        CreatePasswordCredential(user_id, "a@x.com", "s3cretpass")
    )

    (credential,) = credentials.added
    assert (credential.user_id, credential.email) == (user_id, "a@x.com")
    assert credential.password_hash.startswith("$argon2")
    assert "s3cretpass" not in credential.password_hash
