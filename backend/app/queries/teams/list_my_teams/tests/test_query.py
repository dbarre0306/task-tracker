import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.keyset import encode_cursor
from app.queries.teams.list_my_teams.model import TeamListItem
from app.queries.teams.list_my_teams.query import SqlMyTeamsQuery
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_team, insert_user

pytestmark = pytest.mark.db


async def _join(
    session: AsyncSession, user_id: uuid.UUID, name: str, role: Role = Role.OWNER
) -> uuid.UUID:
    team = await insert_team(session, name=name)
    await insert_membership(session, user_id, team.id, role)
    return team.id


async def test_lists_own_teams_with_role_ordered_by_name(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    other = await insert_user(db_session)
    b = await _join(db_session, user.id, "Bravo", Role.CONTRIBUTOR)
    a = await _join(db_session, user.id, "Alpha", Role.OWNER)
    await _join(db_session, other.id, "Charlie")

    items, next_cursor = await SqlMyTeamsQuery(db_session).list_for_user(
        user.id, limit=10, cursor=None
    )

    assert [(i.id, i.role) for i in items] == [(a, Role.OWNER), (b, Role.CONTRIBUTOR)]
    assert next_cursor == ""


async def test_each_item_has_the_teams_id_name_slug_and_the_role(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session, name="Acme", slug="acme")
    await insert_membership(db_session, user.id, team.id, Role.VIEWER)

    items, _ = await SqlMyTeamsQuery(db_session).list_for_user(user.id, limit=5, cursor=None)

    assert items == [TeamListItem(team.id, "Acme", "acme", Role.VIEWER)]


async def test_pages_without_gaps_or_repeats(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    # Same name twice: the id breaks the tie, so no row is skipped between pages.
    ids = [await _join(db_session, user.id, n) for n in ["A", "B", "B", "C", "D"]]
    query = SqlMyTeamsQuery(db_session)

    seen: list[uuid.UUID] = []
    cursor: str | None = None
    pages = 0
    while True:
        items, next_cursor = await query.list_for_user(user.id, limit=2, cursor=cursor)
        seen += [i.id for i in items]
        pages += 1
        if not next_cursor:
            break
        assert len(items) == 2
        cursor = next_cursor

    assert pages == 3
    assert sorted(seen) == sorted(ids)
    assert len(set(seen)) == 5


async def test_an_exact_page_has_no_next_cursor(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    await _join(db_session, user.id, "A")
    await _join(db_session, user.id, "B")

    items, next_cursor = await SqlMyTeamsQuery(db_session).list_for_user(
        user.id, limit=2, cursor=None
    )

    assert len(items) == 2
    assert next_cursor == ""


async def test_a_user_without_teams_lists_nothing(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)

    result = await SqlMyTeamsQuery(db_session).list_for_user(user.id, limit=5, cursor=None)

    assert result == ([], "")


@pytest.mark.parametrize(
    "cursor",
    ["not-a-cursor", encode_cursor(["only-one"]), encode_cursor(["Name", "not-a-uuid"])],
)
async def test_rejects_a_cursor_it_could_not_have_issued(
    db_session: AsyncSession, cursor: str
) -> None:
    user = await insert_user(db_session)

    with pytest.raises(DomainValidationError) as exc:
        await SqlMyTeamsQuery(db_session).list_for_user(user.id, limit=5, cursor=cursor)

    assert exc.value.code == "invalid_cursor"
