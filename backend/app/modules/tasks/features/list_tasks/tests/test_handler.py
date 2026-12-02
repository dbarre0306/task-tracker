import uuid
from dataclasses import dataclass

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.list_tasks import handler
from app.modules.tasks.features.list_tasks.handler import ListTasks
from app.modules.tasks.features.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.modules.users.features.get_users.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")


class FakeTasks:
    """Returns the project's tasks and the cursor "next", and remembers what it was asked."""

    def __init__(self, *tasks: Task) -> None:
        self._tasks = tasks
        self.asked: tuple[int, str | None] | None = None

    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Task], str]:
        self.asked = (limit, cursor)
        return [t for t in self._tasks if t.project_id == project_id], "next"


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


def _task(
    number: int, project_id: uuid.UUID = PROJECT.id, assignee_id: uuid.UUID | None = None
) -> Task:
    return Task(
        project_id,
        "API",
        number,
        f"Task {number}",
        reporter_id=uuid.uuid4(),
        assignee_id=assignee_id,
    )


def _user(name: str) -> UserDTO:
    return UserDTO(id=uuid.uuid4(), email=f"{name}@x.co", full_name=name, is_active=True)


class FakeUsers:
    """Knows some users and remembers every lookup it was asked for."""

    def __init__(self, *users: UserDTO) -> None:
        self._users = users
        self.asked: list[list[uuid.UUID]] = []

    async def __call__(self, user_ids: list[uuid.UUID]) -> list[UserDTO]:
        self.asked.append(list(user_ids))
        return [u for u in self._users if u.id in user_ids]


def _uow(
    tasks: FakeTasks | None = None,
    project: ProjectDTO | None = PROJECT,
    role: Role | None = Role.VIEWER,
    users: FakeUsers | None = None,
) -> ListTasksUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        ListTasksUnitOfWork,
        tasks=tasks or FakeTasks(),
        memberships=FakeMemberships(role),
        find_project=find_project,
        get_users=users or FakeUsers(),
    )


def _list(cursor: str = "", limit: int = 25) -> ListTasks:
    return ListTasks(PROJECT.id, cursor, limit)


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_lists_the_projects_tasks(role: Role) -> None:
    mine, other = _task(1), _task(1, uuid.uuid4())

    page = await handler.handle(_list(), ACTOR, _uow(FakeTasks(mine, other), role=role))

    assert page.tasks == [mine]


async def test_passes_the_page_size_and_cursor_on_and_returns_the_next_cursor() -> None:
    fake = FakeTasks(_task(1))

    page = await handler.handle(_list(cursor="abc", limit=5), ACTOR, _uow(fake))

    assert fake.asked == (5, "abc")
    assert page.next_cursor == "next"


async def test_no_cursor_asks_for_the_first_page() -> None:
    fake = FakeTasks()

    await handler.handle(_list(), ACTOR, _uow(fake))

    assert fake.asked == (25, None)


async def test_unknown_project_is_not_found() -> None:
    with pytest.raises(NotFound):
        await handler.handle(_list(), ACTOR, _uow(FakeTasks(_task(1)), project=None))


async def test_non_member_gets_the_same_not_found_as_an_unknown_project() -> None:
    fake = FakeTasks(_task(1))

    with pytest.raises(NotFound) as unknown:
        await handler.handle(_list(), ACTOR, _uow(fake, project=None, role=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(_list(), ACTOR, _uow(fake, role=None))

    assert unknown.value.message == outsider.value.message
    assert fake.asked is None


async def test_names_each_assignee_from_the_users_module() -> None:
    ada, vic = _user("Ada Lovelace"), _user("Vic")
    tasks = FakeTasks(_task(1, assignee_id=ada.id), _task(2, assignee_id=vic.id), _task(3))

    page = await handler.handle(_list(), ACTOR, _uow(tasks, users=FakeUsers(ada, vic)))

    assert page.assignee_names == {ada.id: "Ada Lovelace", vic.id: "Vic"}


async def test_asks_for_each_distinct_assignee_once() -> None:
    ada, vic = _user("Ada"), _user("Vic")
    tasks = FakeTasks(
        _task(1, assignee_id=ada.id), _task(2, assignee_id=ada.id), _task(3, assignee_id=vic.id)
    )
    users = FakeUsers(ada, vic)

    await handler.handle(_list(), ACTOR, _uow(tasks, users=users))

    assert len(users.asked) == 1
    assert sorted(users.asked[0]) == sorted([ada.id, vic.id])


async def test_an_assignee_without_a_user_has_no_name() -> None:
    tasks = FakeTasks(_task(1, assignee_id=uuid.uuid4()))

    page = await handler.handle(_list(), ACTOR, _uow(tasks, users=FakeUsers()))

    assert page.assignee_names == {}
    assert len(page.tasks) == 1


async def test_unassigned_tasks_do_not_look_anyone_up() -> None:
    users = FakeUsers()

    await handler.handle(_list(), ACTOR, _uow(FakeTasks(_task(1), _task(2)), users=users))

    assert users.asked == []
