import uuid

from app.queries.users.list_people import handler
from app.queries.users.list_people.handler import ListPeople, PeoplePage
from app.queries.users.list_people.model import Person
from app.queries.users.list_people.unit_of_work import ListPeopleUnitOfWork
from app.shared.actor import Actor
from tests.helpers.uow import fake_uow


class FakePeople:
    """Returns the given page and remembers what it was asked."""

    def __init__(self, people: list[Person], has_more: bool = False, count: int = 0) -> None:
        self._page = (people, has_more)
        self._count = count
        self.asked: list[tuple[uuid.UUID, str, int]] = []
        self.counted: list[uuid.UUID] = []

    async def list_for_workspace_of(
        self, user_id: uuid.UUID, *, text: str, limit: int
    ) -> tuple[list[Person], bool]:
        self.asked.append((user_id, text, limit))
        return self._page

    async def count_workspace_of(self, user_id: uuid.UUID) -> int:
        self.counted.append(user_id)
        return self._count


async def test_lists_the_actors_workspace_with_the_search_and_limit() -> None:
    actor = Actor(uuid.uuid4())
    ann = Person(uuid.uuid4(), "ann@x.test", "Ann")
    fake = FakePeople([ann], has_more=True, count=14)

    page = await handler.handle(
        ListPeople("an", 5), actor, fake_uow(ListPeopleUnitOfWork, people=fake)
    )

    assert page == PeoplePage([ann], has_more=True, people_count=14)
    assert fake.asked == [(actor.user_id, "an", 5)]
    assert fake.counted == [actor.user_id]
