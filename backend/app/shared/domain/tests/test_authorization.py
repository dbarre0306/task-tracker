import uuid
from dataclasses import dataclass

import pytest

from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, items: dict[tuple[uuid.UUID, uuid.UUID], Role]) -> None:
        self._items = items

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        role = self._items.get((user_id, org_id))
        return FakeMembership(role) if role is not None else None


class FakeUoW:
    def __init__(self, items: dict[tuple[uuid.UUID, uuid.UUID], Role]) -> None:
        self.memberships = FakeMemberships(items)


USER = Actor(user_id=uuid.uuid4())
ORG = uuid.uuid4()


async def test_member_returns_membership() -> None:
    uow = FakeUoW({(USER.user_id, ORG): Role.CONTRIBUTOR})

    membership = await authorize(uow, USER, Action.TASK_WRITE, org_id=ORG)

    assert membership.role is Role.CONTRIBUTOR


async def test_non_member_is_not_found() -> None:
    uow = FakeUoW({})

    with pytest.raises(NotFound) as exc:
        await authorize(uow, USER, Action.ORG_READ, org_id=ORG)

    assert exc.value.code == "not_found"


async def test_unknown_org_is_not_found_with_same_message_as_non_member() -> None:
    other_org = uuid.uuid4()
    uow = FakeUoW({(uuid.uuid4(), ORG): Role.OWNER})  # someone else's org

    with pytest.raises(NotFound) as non_member_error:
        await authorize(uow, USER, Action.ORG_READ, org_id=ORG)
    with pytest.raises(NotFound) as unknown_org_error:
        await authorize(uow, USER, Action.ORG_READ, org_id=other_org)

    assert non_member_error.value.message == unknown_org_error.value.message


async def test_viewer_denied_manage_is_permission_denied() -> None:
    uow = FakeUoW({(USER.user_id, ORG): Role.VIEWER})

    with pytest.raises(PermissionDenied) as exc:
        await authorize(uow, USER, Action.ORG_MANAGE, org_id=ORG)

    assert exc.value.code == "permission_denied"


async def test_membership_in_another_org_does_not_grant_access() -> None:
    other_org = uuid.uuid4()
    uow = FakeUoW({(USER.user_id, other_org): Role.OWNER})

    with pytest.raises(NotFound):
        await authorize(uow, USER, Action.ORG_READ, org_id=ORG)
