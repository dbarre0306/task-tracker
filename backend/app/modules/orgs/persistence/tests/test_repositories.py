import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.persistence.repositories import (
    SqlMembershipRepository,
    SqlOrganizationRepository,
)
from app.persistence.errors import translate
from app.persistence.keyset import encode_cursor
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_organization, insert_user
from tests.helpers.factories import make_membership, make_organization

pytestmark = pytest.mark.db


async def test_organization_add_then_get(db_session: AsyncSession) -> None:
    repo = SqlOrganizationRepository(db_session)
    org = make_organization(name="Acme", slug="acme")

    await repo.add(org)
    db_session.expunge(org)

    stored = await repo.get(org.id)
    assert stored is not None
    assert (stored.name, stored.slug) == ("Acme", "acme")


async def test_organization_get_unknown_is_none(db_session: AsyncSession) -> None:
    assert await SqlOrganizationRepository(db_session).get(uuid.uuid4()) is None


async def test_membership_add_then_get(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    repo = SqlMembershipRepository(db_session)
    membership = make_membership(user.id, org.id, Role.CONTRIBUTOR)

    await repo.add(membership)
    db_session.expunge(membership)

    stored = await repo.get(user.id, org.id)
    assert stored is not None
    assert stored.role is Role.CONTRIBUTOR


async def test_membership_get_is_scoped_to_user_and_org(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    other = await insert_user(db_session)
    org = await insert_organization(db_session)
    other_org = await insert_organization(db_session)
    await insert_membership(db_session, user.id, org.id)
    repo = SqlMembershipRepository(db_session)

    assert await repo.get(other.id, org.id) is None
    assert await repo.get(user.id, other_org.id) is None
    assert await repo.get(user.id, org.id) is not None


async def _join(
    session: AsyncSession, user_id: uuid.UUID, name: str, role: Role = Role.OWNER
) -> uuid.UUID:
    org = await insert_organization(session, name=name)
    await insert_membership(session, user_id, org.id, role)
    return org.id


async def test_list_for_user_returns_own_orgs_with_role_ordered_by_name(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    other = await insert_user(db_session)
    b = await _join(db_session, user.id, "Bravo", Role.CONTRIBUTOR)
    a = await _join(db_session, user.id, "Alpha", Role.OWNER)
    await _join(db_session, other.id, "Charlie")

    items, next_cursor = await SqlMembershipRepository(db_session).list_for_user(
        user.id, limit=10, cursor=None
    )

    assert [(i.org.id, i.role) for i in items] == [(a, Role.OWNER), (b, Role.CONTRIBUTOR)]
    assert next_cursor == ""


async def test_list_for_user_pages_without_gaps_or_repeats(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    # Same name twice: the id breaks the tie, so no row is skipped between pages.
    ids = [await _join(db_session, user.id, n) for n in ["A", "B", "B", "C", "D"]]
    repo = SqlMembershipRepository(db_session)

    seen: list[uuid.UUID] = []
    cursor: str | None = None
    pages = 0
    while True:
        items, next_cursor = await repo.list_for_user(user.id, limit=2, cursor=cursor)
        seen += [i.org.id for i in items]
        pages += 1
        if not next_cursor:
            break
        assert len(items) == 2
        cursor = next_cursor

    assert pages == 3
    assert sorted(seen) == sorted(ids)
    assert len(set(seen)) == 5


async def test_list_for_user_exact_page_has_no_next_cursor(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    await _join(db_session, user.id, "A")
    await _join(db_session, user.id, "B")

    items, next_cursor = await SqlMembershipRepository(db_session).list_for_user(
        user.id, limit=2, cursor=None
    )

    assert len(items) == 2
    assert next_cursor == ""


async def test_list_for_user_empty(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)

    result = await SqlMembershipRepository(db_session).list_for_user(user.id, limit=5, cursor=None)

    assert result == ([], "")


@pytest.mark.parametrize(
    "cursor",
    ["not-a-cursor", encode_cursor(["only-one"]), encode_cursor(["Name", "not-a-uuid"])],
)
async def test_list_for_user_rejects_bad_cursor(db_session: AsyncSession, cursor: str) -> None:
    user = await insert_user(db_session)

    with pytest.raises(DomainValidationError) as exc:
        await SqlMembershipRepository(db_session).list_for_user(user.id, limit=5, cursor=cursor)

    assert exc.value.code == "invalid_cursor"


async def test_duplicate_slug_translates_to_slug_taken(db_session: AsyncSession) -> None:
    await insert_organization(db_session, slug="taken")

    with pytest.raises(IntegrityError) as exc:
        await insert_organization(db_session, slug="taken")

    translated = translate(exc.value)
    assert isinstance(translated, DomainValidationError)
    assert translated.code == "slug_taken"


async def test_duplicate_membership_translates_to_already_member(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    await insert_membership(db_session, user.id, org.id)

    with pytest.raises(IntegrityError) as exc:
        await insert_membership(db_session, user.id, org.id, Role.VIEWER)

    translated = translate(exc.value)
    assert isinstance(translated, DomainValidationError)
    assert translated.code == "already_member"
    assert translated.message == "That user is already a member."


async def test_membership_list_for_org_is_scoped_and_ordered_by_join_time(
    db_session: AsyncSession,
) -> None:
    first = await insert_user(db_session)
    second = await insert_user(db_session)
    outsider = await insert_user(db_session)
    org = await insert_organization(db_session)
    other_org = await insert_organization(db_session)
    early, late = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, tzinfo=UTC)
    # Inserted out of order on purpose.
    for user, when in ((second, late), (first, early)):
        db_session.add(make_membership(user.id, org.id, Role.CONTRIBUTOR, created_at=when))
    await db_session.flush()
    await insert_membership(db_session, outsider.id, other_org.id)

    members = await SqlMembershipRepository(db_session).list_for_org(org.id)

    assert [m.user_id for m in members] == [first.id, second.id]


async def test_membership_list_for_unknown_org_is_empty(db_session: AsyncSession) -> None:
    assert await SqlMembershipRepository(db_session).list_for_org(uuid.uuid4()) == []
