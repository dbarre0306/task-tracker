import uuid

import pytest

from app.modules.registration.domain.people import MAX_PEOPLE_PER_WORKSPACE
from app.modules.registration.features.create_person import handler
from app.modules.registration.features.create_person.handler import CreatePerson
from app.modules.registration.features.create_person.unit_of_work import CreatePersonUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.modules.workspaces.features.lock_workspace.local_endpoint import WorkspaceDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, PermissionDenied
from tests.helpers.uow import fake_uow

WORKSPACE = WorkspaceDTO(id=uuid.uuid4(), name="Blue Harbor", slug="blueharbor")


def _user(email: str, full_name: str = "Someone") -> UserDTO:
    return UserDTO(
        id=uuid.uuid4(),
        email=email,
        full_name=full_name,
        workspace_id=WORKSPACE.id,
        is_active=True,
    )


CREATOR = _user("dbarre@blueharbor.test", "Dana Barre")


class FakeLocalEndpoints:
    """Stands in for the local endpoints the unit of work calls, and records what they did."""

    def __init__(self, *, owner: bool = True, people: int = 1) -> None:
        self.users = {CREATOR.email: CREATOR}
        self.owner = owner
        self.people = people
        self.calls: list[str] = []
        self.copies: list[tuple[uuid.UUID, uuid.UUID, str]] = []

    async def get_user(self, user_id: uuid.UUID) -> UserDTO | None:
        return next((u for u in self.users.values() if u.id == user_id), None)

    async def owns_a_team(self, user_id: uuid.UUID) -> bool:
        self.calls.append("owns_a_team")
        return self.owner

    async def lock_workspace(self, workspace_id: uuid.UUID) -> WorkspaceDTO | None:
        self.calls.append("lock_workspace")
        return WORKSPACE if workspace_id == WORKSPACE.id else None

    async def count_users(self, workspace_id: uuid.UUID) -> int:
        self.calls.append("count_users")
        return self.people

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return self.users.get(email)

    async def create_user(self, email: str, full_name: str, workspace_id: uuid.UUID) -> UserDTO:
        self.calls.append("create_user")
        user = _user(email, full_name)
        self.users[email] = user
        return user

    async def copy_password_credential(
        self, from_user_id: uuid.UUID, to_user_id: uuid.UUID, to_email: str
    ) -> None:
        self.copies.append((from_user_id, to_user_id, to_email))


def _uow(endpoints: FakeLocalEndpoints) -> CreatePersonUnitOfWork:
    names = [n for n in vars(FakeLocalEndpoints) if not n.startswith("_")]
    return fake_uow(CreatePersonUnitOfWork, **{n: getattr(endpoints, n) for n in names})


async def _create(endpoints: FakeLocalEndpoints, full_name: str = "Jo Smith") -> UserDTO:
    return await handler.handle(CreatePerson(full_name), Actor(CREATOR.id), _uow(endpoints))


async def test_creates_the_person_in_the_workspace_with_a_login_email() -> None:
    endpoints = FakeLocalEndpoints()

    person = await _create(endpoints, "Jo Smith")

    assert (person.email, person.full_name, person.workspace_id) == (
        "jsmith@blueharbor.test",
        "Jo Smith",
        WORKSPACE.id,
    )


async def test_the_person_signs_in_with_the_creators_password() -> None:
    endpoints = FakeLocalEndpoints()

    person = await _create(endpoints)

    assert endpoints.copies == [(CREATOR.id, person.id, person.email)]


async def test_a_taken_address_is_numbered() -> None:
    endpoints = FakeLocalEndpoints()

    first = await _create(endpoints, "Jo Smith")
    second = await _create(endpoints, "Jay Smith")
    third = await _create(endpoints, "J. Smith")

    assert [first.email, second.email, third.email] == [
        "jsmith@blueharbor.test",
        "jsmith2@blueharbor.test",
        "jsmith3@blueharbor.test",
    ]


async def test_someone_who_owns_no_team_may_not_create_anyone() -> None:
    endpoints = FakeLocalEndpoints(owner=False)

    with pytest.raises(PermissionDenied):
        await _create(endpoints)

    assert endpoints.calls == ["owns_a_team"]
    assert endpoints.copies == []


async def test_the_workspace_is_locked_before_counting_and_creating() -> None:
    endpoints = FakeLocalEndpoints()

    await _create(endpoints)

    assert endpoints.calls == ["owns_a_team", "lock_workspace", "count_users", "create_user"]


async def test_a_full_workspace_takes_no_one_else() -> None:
    endpoints = FakeLocalEndpoints(people=MAX_PEOPLE_PER_WORKSPACE)

    with pytest.raises(DomainValidationError) as exc:
        await _create(endpoints)

    assert exc.value.code == "people_limit_reached"
    assert "create_user" not in endpoints.calls


async def test_one_short_of_the_cap_may_still_add() -> None:
    endpoints = FakeLocalEndpoints(people=MAX_PEOPLE_PER_WORKSPACE - 1)

    await _create(endpoints)

    assert "create_user" in endpoints.calls
