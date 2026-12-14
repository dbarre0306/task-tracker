import uuid
from typing import Any

import pytest

from app.modules.teams.domain.membership import Membership
from app.modules.teams.features.remove_member import handler
from app.modules.teams.features.remove_member.handler import RemoveMember
from app.modules.teams.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class Recorder:
    """Stands in for the unit of work's `record_entry`."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def __call__(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)


class FakeMemberships:
    def __init__(self, *existing: Membership) -> None:
        self.rows = list(existing)

    async def get(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None:
        return next((m for m in self.rows if (m.user_id, m.team_id) == (user_id, team_id)), None)

    async def lock_owners(self, team_id: uuid.UUID) -> list[Membership]:
        return [m for m in self.rows if m.team_id == team_id and m.role == Role.OWNER]

    async def remove(self, membership: Membership) -> None:
        self.rows.remove(membership)


async def test_removes_the_membership() -> None:
    team_id, user_id = uuid.uuid4(), uuid.uuid4()
    other = Membership(uuid.uuid4(), team_id, Role.OWNER)
    memberships = FakeMemberships(Membership(user_id, team_id, Role.CONTRIBUTOR), other)
    uow = fake_uow(RemoveMemberUnitOfWork, record_entry=Recorder(), memberships=memberships)

    await handler.handle(RemoveMember(team_id, user_id), ACTOR, uow)

    assert memberships.rows == [other]


async def test_non_member_is_not_found() -> None:
    user_id = uuid.uuid4()
    memberships = FakeMemberships(Membership(user_id, uuid.uuid4(), Role.CONTRIBUTOR))
    uow = fake_uow(RemoveMemberUnitOfWork, record_entry=Recorder(), memberships=memberships)

    with pytest.raises(NotFound):
        await handler.handle(RemoveMember(uuid.uuid4(), user_id), ACTOR, uow)

    assert len(memberships.rows) == 1


async def test_the_only_owner_cannot_be_removed() -> None:
    team_id, user_id = uuid.uuid4(), uuid.uuid4()
    memberships = FakeMemberships(
        Membership(user_id, team_id, Role.OWNER),
        Membership(uuid.uuid4(), team_id, Role.CONTRIBUTOR),
    )
    uow = fake_uow(RemoveMemberUnitOfWork, record_entry=Recorder(), memberships=memberships)

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(RemoveMember(team_id, user_id), ACTOR, uow)

    assert exc.value.code == "last_owner"
    assert len(memberships.rows) == 2


async def test_an_owner_can_be_removed_while_another_owner_remains() -> None:
    team_id, user_id = uuid.uuid4(), uuid.uuid4()
    remaining = Membership(uuid.uuid4(), team_id, Role.OWNER)
    memberships = FakeMemberships(Membership(user_id, team_id, Role.OWNER), remaining)
    uow = fake_uow(RemoveMemberUnitOfWork, record_entry=Recorder(), memberships=memberships)

    await handler.handle(RemoveMember(team_id, user_id), ACTOR, uow)

    assert memberships.rows == [remaining]


async def test_records_who_removed_whom_and_their_role() -> None:
    team_id, user_id, recorder = uuid.uuid4(), uuid.uuid4(), Recorder()
    membership = Membership(user_id, team_id, Role.VIEWER)
    uow = fake_uow(
        RemoveMemberUnitOfWork, record_entry=recorder, memberships=FakeMemberships(membership)
    )

    await handler.handle(RemoveMember(team_id, user_id), ACTOR, uow)

    assert recorder.calls == [
        {
            "team_id": team_id,
            "actor_id": ACTOR.user_id,
            "action": "team.member_removed",
            "entity_type": "membership",
            "entity_id": membership.id,
            "changes": {"user_id": str(user_id), "before": {"role": "viewer"}},
        }
    ]


async def test_rejected_removal_records_nothing() -> None:
    team_id, user_id, recorder = uuid.uuid4(), uuid.uuid4(), Recorder()
    uow = fake_uow(
        RemoveMemberUnitOfWork,
        record_entry=recorder,
        memberships=FakeMemberships(Membership(user_id, team_id, Role.OWNER)),
    )

    with pytest.raises(DomainValidationError):
        await handler.handle(RemoveMember(team_id, user_id), ACTOR, uow)

    assert recorder.calls == []


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    uow = fake_uow(RemoveMemberUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(RemoveMember(team_id, uuid.uuid4()), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_MANAGE, team_id)]
