import uuid
from collections.abc import Mapping
from datetime import UTC, datetime

import pytest

from app.modules.registration.domain.sample_workspace import (
    SAMPLE_TEAMS,
    TASKS_PER_PROJECT,
    PlannedTask,
    SampleTag,
)
from app.modules.registration.features.register import handler
from app.modules.registration.features.register.handler import Register
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.modules.workspaces.features.create_workspace.local_endpoint import WorkspaceDTO
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


class FakeLocalEndpoints:
    """Stands in for the other modules' local endpoints the handler calls."""

    def __init__(self) -> None:
        self.workspaces: dict[str, WorkspaceDTO] = {}
        self.users: dict[str, UserDTO] = {}
        self.credentials: list[tuple[list[tuple[uuid.UUID, str]], str]] = []
        self.teams: dict[uuid.UUID, tuple[uuid.UUID, str, str]] = {}
        self.members: list[tuple[uuid.UUID, uuid.UUID, str, Role]] = []
        self.projects: dict[uuid.UUID, tuple[uuid.UUID, str]] = {}
        self.tasks: dict[uuid.UUID, list[PlannedTask]] = {}
        self.tags: dict[uuid.UUID, dict[str, uuid.UUID]] = {}
        self.task_tag_ids: dict[uuid.UUID, Mapping[str, uuid.UUID]] = {}

    async def create_workspace(self, name: str) -> WorkspaceDTO:
        slug = name.replace(" ", "").lower()
        if slug in self.workspaces:
            raise DomainValidationError("workspace_taken", "taken")
        self.workspaces[slug] = WorkspaceDTO(id=uuid.uuid4(), name=name, slug=slug)
        return self.workspaces[slug]

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return self.users.get(email)

    async def create_user(self, email: str, full_name: str, workspace_id: uuid.UUID) -> UserDTO:
        user = UserDTO(
            id=uuid.uuid4(),
            email=email,
            full_name=full_name,
            workspace_id=workspace_id,
            is_active=True,
        )
        self.users[email] = user
        return user

    async def create_password_credentials(
        self, logins: list[tuple[uuid.UUID, str]], password: str
    ) -> None:
        self.credentials.append((logins, password))

    async def create_team(self, owner_id: uuid.UUID, name: str, slug: str) -> uuid.UUID:
        team_id = uuid.uuid4()
        self.teams[team_id] = (owner_id, name, slug)
        return team_id

    async def add_member(
        self, actor_id: uuid.UUID, team_id: uuid.UUID, user_id: uuid.UUID, role: Role
    ) -> None:
        # Kept by email, which is what the tests know the teammates by.
        [email] = [e for e, u in self.users.items() if u.id == user_id]
        self.members.append((actor_id, team_id, email, role))

    async def create_project(
        self, actor_id: uuid.UUID, team_id: uuid.UUID, name: str, key: str
    ) -> uuid.UUID:
        project_id = uuid.uuid4()
        self.projects[project_id] = (team_id, key)
        return project_id

    async def create_sample_tags(
        self, actor_id: uuid.UUID, team_id: uuid.UUID, tags: list[SampleTag]
    ) -> dict[str, uuid.UUID]:
        self.tags[team_id] = {tag.name: uuid.uuid4() for tag in tags}
        return self.tags[team_id]

    async def create_sample_tasks(
        self,
        actor_id: uuid.UUID,
        project_id: uuid.UUID,
        tasks: list[PlannedTask],
        tag_ids: Mapping[str, uuid.UUID],
    ) -> None:
        self.tasks[project_id] = tasks
        self.task_tag_ids[project_id] = tag_ids


@pytest.fixture
def endpoints() -> FakeLocalEndpoints:
    return FakeLocalEndpoints()


@pytest.fixture
def uow(endpoints: FakeLocalEndpoints) -> RegisterUnitOfWork:
    names = [n for n in vars(FakeLocalEndpoints) if not n.startswith("_")]
    return fake_uow(RegisterUnitOfWork, **{n: getattr(endpoints, n) for n in names})


async def test_the_visitor_signs_in_as_initial_and_last_name_at_the_workspace(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    user = await handler.handle(Register("Dana Barre", "Blue Harbor", "s3cretpass"), uow, NOW)

    assert (user.email, user.full_name) == ("dbarre@blueharbor.test", "Dana Barre")
    assert user.workspace_id == endpoints.workspaces["blueharbor"].id


async def test_everyone_in_the_workspace_shares_the_visitors_password(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    await handler.handle(Register("Dana Barre", "Blue Harbor", "s3cretpass"), uow, NOW)

    [(logins, password)] = endpoints.credentials
    assert password == "s3cretpass"
    assert sorted(email for _, email in logins) == sorted(endpoints.users)
    assert len(logins) == 1 + sum(len(team.people) for team in SAMPLE_TEAMS)
    assert {u.workspace_id for u in endpoints.users.values()} == {
        endpoints.workspaces["blueharbor"].id
    }


async def test_the_visitor_owns_the_sample_teams_with_their_people_and_projects(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    user = await handler.handle(Register("Dana Barre", "Blue Harbor", "s3cretpass"), uow, NOW)

    assert sorted(name for _, name, _ in endpoints.teams.values()) == sorted(
        team.name for team in SAMPLE_TEAMS
    )
    assert {owner for owner, _, _ in endpoints.teams.values()} == {user.id}
    assert ("praman@blueharbor.test", Role.CONTRIBUTOR) in [(m[2], m[3]) for m in endpoints.members]
    assert ("oadeyemi@blueharbor.test", Role.VIEWER) in [(m[2], m[3]) for m in endpoints.members]
    assert len(endpoints.projects) == sum(len(team.projects) for team in SAMPLE_TEAMS)
    assert all(len(tasks) == TASKS_PER_PROJECT for tasks in endpoints.tasks.values())


async def test_each_team_gets_its_sample_tags_and_its_tasks_only_those(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    await handler.handle(Register("Dana Barre", "Blue Harbor", "s3cretpass"), uow, NOW)

    by_name = {name: team_id for team_id, (_, name, _) in endpoints.teams.items()}
    for spec in SAMPLE_TEAMS:
        team_tags = endpoints.tags[by_name[spec.name]]
        assert list(team_tags) == [tag.name for tag in spec.tags]
        team_projects = [p for p, (t, _) in endpoints.projects.items() if t == by_name[spec.name]]
        for project_id in team_projects:
            assert endpoints.task_tag_ids[project_id] == team_tags
            assert all(set(t.tags) <= set(team_tags) for t in endpoints.tasks[project_id])


async def test_viewers_are_never_given_tasks(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    await handler.handle(Register("Dana Barre", "Blue Harbor", "s3cretpass"), uow, NOW)

    viewers = {endpoints.users[m[2]].id for m in endpoints.members if m[3] is Role.VIEWER}
    for tasks in endpoints.tasks.values():
        assert not any(t.assignee_id in viewers or t.reporter_id in viewers for t in tasks)


async def test_a_visitor_named_like_a_colleague_keeps_their_name(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    user = await handler.handle(Register("Priya Raman", "Blue Harbor", "s3cretpass"), uow, NOW)

    assert user.full_name == "Priya Raman"
    assert [u.full_name for u in endpoints.users.values()].count("Priya Raman") == 1


async def test_taken_workspace_creates_nobody(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    await handler.handle(Register("Dana Barre", "Blue Harbor", "s3cretpass"), uow, NOW)
    count = len(endpoints.users)

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(Register("Ann Other", "blue harbor", "otherpass1"), uow, NOW)

    assert exc.value.code == "workspace_taken"
    assert len(endpoints.users) == count


async def test_an_address_held_from_before_workspaces_counts_as_taken(
    endpoints: FakeLocalEndpoints, uow: RegisterUnitOfWork
) -> None:
    await endpoints.create_user("priya@aurora.test", "Priya", uuid.uuid4())

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(Register("Priya", "Aurora", "s3cretpass"), uow, NOW)

    assert exc.value.code == "workspace_taken"
    assert endpoints.credentials == []
