import uuid

from app.modules.users.domain.user import User
from app.modules.users.features.create_user.handler import CreateUser, handle
from app.modules.users.features.create_user.unit_of_work import CreateUserUnitOfWork
from tests.helpers.uow import fake_uow


class FakeUsers:
    def __init__(self) -> None:
        self.added: list[User] = []

    def add(self, user: User) -> None:
        self.added.append(user)


async def test_adds_an_active_user_and_returns_it() -> None:
    users = FakeUsers()

    workspace_id = uuid.uuid4()
    uow = fake_uow(CreateUserUnitOfWork, users=users)

    user = await handle(CreateUser("a@x.com", "Ada", workspace_id), uow)

    assert users.added == [user]
    assert (user.email, user.full_name, user.is_active) == ("a@x.com", "Ada", True)
    assert user.workspace_id == workspace_id
