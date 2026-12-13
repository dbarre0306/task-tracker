import uuid

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.features.create_password_credential.handler import (
    CreatePasswordCredentials,
    Login,
    handle,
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

    await handle(CreatePasswordCredentials([Login(user_id, "a@x.com")], "s3cretpass"), uow)

    (credential,) = credentials.added
    assert (credential.user_id, credential.email) == (user_id, "a@x.com")
    assert credential.password_hash.startswith("$argon2")
    assert "s3cretpass" not in credential.password_hash


async def test_logins_sharing_a_password_share_one_hash() -> None:
    credentials = FakeCredentials()
    uow = fake_uow(CreatePasswordCredentialUnitOfWork, credentials=credentials)
    logins = [Login(uuid.uuid4(), "a@x.com"), Login(uuid.uuid4(), "b@x.com")]

    await handle(CreatePasswordCredentials(logins, "s3cretpass"), uow)

    first, second = credentials.added
    assert [c.email for c in credentials.added] == ["a@x.com", "b@x.com"]
    assert first.password_hash == second.password_hash
