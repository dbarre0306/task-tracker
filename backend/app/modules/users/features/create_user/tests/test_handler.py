from app.modules.users.domain.user import User
from app.modules.users.features.create_user.handler import CreateUser, CreateUserHandler


class FakeUsers:
    def __init__(self) -> None:
        self.added: list[User] = []

    def add(self, user: User) -> None:
        self.added.append(user)


class FakeUoW:
    def __init__(self) -> None:
        self.users = FakeUsers()


async def test_adds_an_active_user_and_returns_it() -> None:
    uow = FakeUoW()

    user = await CreateUserHandler(uow).handle(CreateUser("a@x.com", "Ada"))

    assert uow.users.added == [user]
    assert (user.email, user.full_name, user.is_active) == ("a@x.com", "Ada", True)
