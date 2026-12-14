import uuid
from typing import Any

import pytest

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team_member import TeamMember
from app.modules.teams.features.set_member_wip_limit import handler
from app.modules.teams.features.set_member_wip_limit.handler import SetMemberWipLimit
from app.modules.teams.features.set_member_wip_limit.unit_of_work import (
    SetMemberWipLimitUnitOfWork,
)
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

WORKSPACE_ID = uuid.uuid4()

ACTOR = Actor(uuid.uuid4())
ANN = UserDTO(
    id=uuid.uuid4(), email="ann@x.com", full_name="Ann", workspace_id=WORKSPACE_ID, is_active=True
)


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


async def get_user(user_id: uuid.UUID) -> UserDTO | None:
    return ANN if user_id == ANN.id else None


def _uow(*memberships: Membership, recorder: Recorder | None = None) -> SetMemberWipLimitUnitOfWork:
    return fake_uow(
        SetMemberWipLimitUnitOfWork,
        memberships=FakeMemberships(*memberships),
        get_user=get_user,
        record_entry=recorder or Recorder(),
    )


@pytest.fixture(autouse=True)
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


@pytest.mark.parametrize("limit", [5, None])
async def test_sets_the_limit_and_returns_the_member(limit: int | None) -> None:
    team_id = uuid.uuid4()
    membership = Membership(ANN.id, team_id, Role.CONTRIBUTOR)

    member = await handler.handle(
        SetMemberWipLimit(team_id, ANN.id, limit), ACTOR, _uow(membership)
    )

    assert member == TeamMember(ANN.id, "ann@x.com", "Ann", Role.CONTRIBUTOR, limit)
    assert membership.wip_limit == limit


async def test_non_member_is_not_found() -> None:
    other_team = Membership(ANN.id, uuid.uuid4(), Role.CONTRIBUTOR)

    with pytest.raises(NotFound):
        await handler.handle(SetMemberWipLimit(uuid.uuid4(), ANN.id, 2), ACTOR, _uow(other_team))


async def test_records_the_limit_before_and_after_only_when_it_changes() -> None:
    team_id, recorder = uuid.uuid4(), Recorder()
    membership = Membership(ANN.id, team_id, Role.CONTRIBUTOR)
    uow = _uow(membership, recorder=recorder)

    await handler.handle(SetMemberWipLimit(team_id, ANN.id, 1), ACTOR, uow)
    await handler.handle(SetMemberWipLimit(team_id, ANN.id, 1), ACTOR, uow)

    assert recorder.calls == [
        {
            "team_id": team_id,
            "actor_id": ACTOR.user_id,
            "action": "team.member_wip_limit_changed",
            "entity_type": "membership",
            "entity_id": membership.id,
            "changes": {
                "user_id": str(ANN.id),
                "before": {"wip_limit": 3},
                "after": {"wip_limit": 1},
            },
        }
    ]


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id = uuid.uuid4()
    spy = stub_authorize(monkeypatch, PermissionDenied())
    uow = fake_uow(SetMemberWipLimitUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(SetMemberWipLimit(team_id, ANN.id, 2), ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.TEAM_MANAGE, team_id)]
