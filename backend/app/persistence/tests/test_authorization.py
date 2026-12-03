import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.authorization import AuthUnitOfWork, SqlOrgRoles, check_role
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.db import insert_membership, insert_organization, insert_user


def test_role_that_allows_the_action_passes() -> None:
    check_role(Role.CONTRIBUTOR, Action.TASK_WRITE)


def test_non_member_is_not_found() -> None:
    with pytest.raises(NotFound) as exc:
        check_role(None, Action.ORG_READ)

    assert exc.value.code == "not_found"
    assert exc.value.message == NotFound("organization").message


def test_role_without_the_permission_is_denied() -> None:
    with pytest.raises(PermissionDenied) as exc:
        check_role(Role.VIEWER, Action.ORG_MANAGE)

    assert exc.value.code == "permission_denied"


async def _member(session: AsyncSession, role: Role) -> tuple[Actor, uuid.UUID]:
    user, org = await insert_user(session), await insert_organization(session)
    await insert_membership(session, user.id, org.id, role)
    return Actor(user.id), org.id


@pytest.mark.db
async def test_reads_the_members_role_in_that_org_only(db_session: AsyncSession) -> None:
    actor, org_id = await _member(db_session, Role.VIEWER)
    other_org = await insert_organization(db_session)
    await insert_membership(db_session, actor.user_id, other_org.id, Role.OWNER)
    roles = SqlOrgRoles(db_session)

    assert await roles.get(actor.user_id, org_id) is Role.VIEWER
    assert await roles.get(actor.user_id, uuid.uuid4()) is None
    assert await roles.get(uuid.uuid4(), org_id) is None


@pytest.mark.db
async def test_authorize_admits_a_role_that_may_act(db_session: AsyncSession) -> None:
    actor, org_id = await _member(db_session, Role.CONTRIBUTOR)

    await AuthUnitOfWork(db_session).authorize(actor, Action.TASK_WRITE, org_id=org_id)


@pytest.mark.db
async def test_authorize_denies_a_role_that_may_not(db_session: AsyncSession) -> None:
    actor, org_id = await _member(db_session, Role.VIEWER)

    with pytest.raises(PermissionDenied):
        await AuthUnitOfWork(db_session).authorize(actor, Action.ORG_MANAGE, org_id=org_id)


@pytest.mark.db
async def test_non_member_gets_the_same_not_found_as_an_unknown_org(
    db_session: AsyncSession,
) -> None:
    _, org_id = await _member(db_session, Role.OWNER)  # someone else's org
    outsider = Actor((await insert_user(db_session)).id)
    uow = AuthUnitOfWork(db_session)

    with pytest.raises(NotFound) as non_member:
        await uow.authorize(outsider, Action.ORG_READ, org_id=org_id)
    with pytest.raises(NotFound) as unknown_org:
        await uow.authorize(outsider, Action.ORG_READ, org_id=uuid.uuid4())

    assert non_member.value.message == unknown_org.value.message
