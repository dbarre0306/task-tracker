import uuid
from typing import Any

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.teams.features.create_team import handler
from app.modules.teams.features.create_team.handler import CreateTeam
from app.modules.teams.features.create_team.unit_of_work import CreateTeamUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeTeams:
    def __init__(self) -> None:
        self.added: list[Team] = []

    async def add(self, team: Team) -> None:
        self.added.append(team)

    async def get(self, team_id: uuid.UUID) -> Team | None:
        return next((o for o in self.added if o.id == team_id), None)


class FakeMemberships:
    def __init__(self) -> None:
        self.added: list[Membership] = []

    async def add(self, membership: Membership) -> None:
        self.added.append(membership)


class Recorder:
    """Stands in for the unit of work's `record_entry`, noting what had been added by then."""

    def __init__(self, teams: FakeTeams, memberships: FakeMemberships) -> None:
        self.calls: list[dict[str, Any]] = []
        self._teams = teams
        self._memberships = memberships

    async def __call__(self, **kwargs: Any) -> None:
        added = (len(self._teams.added), len(self._memberships.added))
        self.calls.append({"added": added, **kwargs})


WORKSPACE_ID = uuid.uuid4()


async def _get_user(user_id: uuid.UUID) -> UserDTO | None:
    """Every actor exists, in WORKSPACE_ID."""
    return UserDTO(
        id=user_id, email="a@x.com", full_name="A", workspace_id=WORKSPACE_ID, is_active=True
    )


def _setup() -> tuple[Any, FakeTeams, FakeMemberships, Any]:
    teams, memberships = FakeTeams(), FakeMemberships()
    recorder = Recorder(teams, memberships)
    uow = fake_uow(
        CreateTeamUnitOfWork,
        teams=teams,
        memberships=memberships,
        record_entry=recorder,
        get_user=_get_user,
    )
    return uow, teams, memberships, recorder


async def test_creates_team_and_owner_membership() -> None:
    uow, teams, memberships, _ = _setup()
    actor = Actor(uuid.uuid4())

    result = await handler.handle(CreateTeam("Acme", "acme"), actor, uow)

    (team,) = teams.added
    (membership,) = memberships.added
    assert (team.name, team.slug, team.workspace_id) == ("Acme", "acme", WORKSPACE_ID)
    assert (membership.user_id, membership.team_id) == (actor.user_id, team.id)
    assert (membership.role, membership.wip_limit) == (Role.OWNER, 3)
    assert result.team is team
    assert result.role is Role.OWNER


async def test_records_audit_entry_after_team_and_membership_are_added() -> None:
    uow, teams, _, recorder = _setup()
    actor = Actor(uuid.uuid4())

    await handler.handle(CreateTeam("Acme", "acme"), actor, uow)

    (call,) = recorder.calls
    (team,) = teams.added
    assert call["added"] == (1, 1)
    assert call["team_id"] == team.id
    assert call["actor_id"] == actor.user_id
    assert call["action"] == "team.created"
    assert call["entity_type"] == "team"
    assert call["entity_id"] == team.id
    assert call["changes"] == {"after": {"name": "Acme", "slug": "acme"}}
