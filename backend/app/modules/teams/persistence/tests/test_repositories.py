import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.persistence.repositories import (
    SqlMembershipRepository,
    SqlTeamRepository,
)
from app.modules.teams.persistence.tables import teams
from app.persistence.errors import translate
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_team, insert_user
from tests.helpers.factories import make_membership, make_team

pytestmark = pytest.mark.db


async def test_team_add_persists_the_team(db_session: AsyncSession) -> None:
    team = make_team(name="Acme", slug="acme")

    await SqlTeamRepository(db_session).add(team)

    row = (
        await db_session.execute(select(teams.c.name, teams.c.slug).where(teams.c.id == team.id))
    ).one()
    assert tuple(row) == ("Acme", "acme")


async def test_membership_add_then_get(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)
    repo = SqlMembershipRepository(db_session)
    membership = make_membership(user.id, team.id, Role.CONTRIBUTOR)

    await repo.add(membership)
    db_session.expunge(membership)

    stored = await repo.get(user.id, team.id)
    assert stored is not None
    assert stored.role is Role.CONTRIBUTOR


async def test_membership_get_is_scoped_to_user_and_team(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    other = await insert_user(db_session)
    team = await insert_team(db_session)
    other_team = await insert_team(db_session)
    await insert_membership(db_session, user.id, team.id)
    repo = SqlMembershipRepository(db_session)

    assert await repo.get(other.id, team.id) is None
    assert await repo.get(user.id, other_team.id) is None
    assert await repo.get(user.id, team.id) is not None


async def test_duplicate_slug_translates_to_slug_taken(db_session: AsyncSession) -> None:
    await insert_team(db_session, slug="taken")

    with pytest.raises(IntegrityError) as exc:
        await insert_team(db_session, slug="taken")

    translated = translate(exc.value)
    assert isinstance(translated, DomainValidationError)
    assert translated.code == "slug_taken"


async def test_duplicate_membership_translates_to_already_member(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)
    await insert_membership(db_session, user.id, team.id)

    with pytest.raises(IntegrityError) as exc:
        await insert_membership(db_session, user.id, team.id, Role.VIEWER)

    translated = translate(exc.value)
    assert isinstance(translated, DomainValidationError)
    assert translated.code == "already_member"
    assert translated.message == "That user is already a member."
