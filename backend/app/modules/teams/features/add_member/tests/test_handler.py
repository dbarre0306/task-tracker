import uuid
from typing import Any

import pytest

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.teams.domain.team_member import TeamMember
from app.modules.teams.features.add_member import handler
from app.modules.teams.features.add_member.handler import AddMember
from app.modules.teams.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

WORKSPACE_ID = uuid.uuid4()

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class Recorder:
    """Stands in for the unit of work's `record_entry`."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def __call__(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)


class FakeMemberships:
    def __init__(self) -> None:
        self.added: list[Membership] = []

    async def add(self, membership: Membership) -> None:
        self.added.append(membership)

    async def get(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None:
        return next((m for m in self.added if (m.user_id, m.team_id) == (user_id, team_id)), None)


class TeamsIn:
    """Every team asked for exists, in the given workspace."""

    def __init__(self, workspace_id: uuid.UUID) -> None:
        self._workspace_id = workspace_id

    async def get(self, team_id: uuid.UUID) -> Team | None:
        return Team("Team", "team", self._workspace_id, id=team_id)


def _fake_get_user(*dtos: UserDTO):  # type: ignore[no-untyped-def]
    async def get_user(user_id: uuid.UUID) -> UserDTO | None:
        return next((d for d in dtos if d.id == user_id), None)

    return get_user


def _ann() -> UserDTO:
    return UserDTO(
        id=uuid.uuid4(),
        email="ann@x.com",
        full_name="Ann",
        workspace_id=WORKSPACE_ID,
        is_active=True,
    )


async def test_adds_the_user_with_the_chosen_role() -> None:
    team_id, ann = uuid.uuid4(), _ann()
    memberships = FakeMemberships()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=Recorder(),
        memberships=memberships,
        get_user=_fake_get_user(ann),
    )

    member = await handler.handle(AddMember(team_id, ann.id, Role.VIEWER), ACTOR, uow)

    assert member == TeamMember(ann.id, "ann@x.com", "Ann", Role.VIEWER, 3)
    [added] = memberships.added
    assert (added.user_id, added.team_id, added.role) == (ann.id, team_id, Role.VIEWER)


async def test_unknown_user_adds_nobody() -> None:
    memberships = FakeMemberships()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=Recorder(),
        memberships=memberships,
        get_user=_fake_get_user(),
    )

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(AddMember(uuid.uuid4(), uuid.uuid4(), Role.CONTRIBUTOR), ACTOR, uow)

    assert exc.value.code == "user_not_found"
    assert memberships.added == []


async def test_user_of_another_workspace_is_not_found() -> None:
    stranger = UserDTO(
        id=uuid.uuid4(),
        email="ann@x.com",
        full_name="Ann",
        workspace_id=uuid.uuid4(),
        is_active=True,
    )
    memberships = FakeMemberships()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=Recorder(),
        memberships=memberships,
        get_user=_fake_get_user(stranger),
    )

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(AddMember(uuid.uuid4(), stranger.id, Role.VIEWER), ACTOR, uow)

    assert exc.value.code == "user_not_found"
    assert memberships.added == []


async def test_existing_member_is_rejected_and_keeps_their_role() -> None:
    team_id, ann = uuid.uuid4(), _ann()
    memberships = FakeMemberships()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=Recorder(),
        memberships=memberships,
        get_user=_fake_get_user(ann),
    )
    await handler.handle(AddMember(team_id, ann.id, Role.VIEWER), ACTOR, uow)

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(AddMember(team_id, ann.id, Role.OWNER), ACTOR, uow)

    assert exc.value.code == "already_member"
    [only] = memberships.added
    assert only.role == Role.VIEWER


async def test_member_of_another_team_can_be_added() -> None:
    ann = _ann()
    memberships = FakeMemberships()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=Recorder(),
        memberships=memberships,
        get_user=_fake_get_user(ann),
    )
    await handler.handle(AddMember(uuid.uuid4(), ann.id, Role.VIEWER), ACTOR, uow)

    await handler.handle(AddMember(uuid.uuid4(), ann.id, Role.VIEWER), ACTOR, uow)

    assert len(memberships.added) == 2


async def test_records_who_added_whom_with_which_role() -> None:
    team_id, ann = uuid.uuid4(), _ann()
    memberships, recorder = FakeMemberships(), Recorder()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=recorder,
        memberships=memberships,
        get_user=_fake_get_user(ann),
    )

    await handler.handle(AddMember(team_id, ann.id, Role.VIEWER), ACTOR, uow)

    [added] = memberships.added
    assert recorder.calls == [
        {
            "team_id": team_id,
            "actor_id": ACTOR.user_id,
            "action": "team.member_added",
            "entity_type": "membership",
            "entity_id": added.id,
            "changes": {"user_id": str(ann.id), "after": {"role": "viewer"}},
        }
    ]


async def test_rejected_add_records_nothing() -> None:
    recorder = Recorder()
    uow = fake_uow(
        AddMemberUnitOfWork,
        teams=TeamsIn(WORKSPACE_ID),
        record_entry=recorder,
        memberships=FakeMemberships(),
        get_user=_fake_get_user(),
    )

    with pytest.raises(DomainValidationError):
        await handler.handle(AddMember(uuid.uuid4(), uuid.uuid4(), Role.CONTRIBUTOR), ACTOR, uow)

    assert recorder.calls == []


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    uow = fake_uow(AddMemberUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(AddMember(team_id, uuid.uuid4(), Role.VIEWER), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_MANAGE, team_id)]
