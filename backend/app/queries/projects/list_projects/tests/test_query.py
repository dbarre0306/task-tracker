import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.persistence.keyset import encode_cursor
from app.queries.projects.list_projects.model import ProjectListItem
from app.queries.projects.list_projects.query import SqlProjectListQuery
from app.shared.domain.errors import DomainValidationError
from tests.helpers.db import insert_organization, insert_project

pytestmark = pytest.mark.db


async def _org_with(session: AsyncSession, *keys: str) -> uuid.UUID:
    """An org with a project per key, added out of order in one transaction."""
    org = await insert_organization(session)
    for key in keys:
        await insert_project(session, org.id, key, f"Project {key}")
    return org.id


async def _keys(
    session: AsyncSession, org_id: uuid.UUID, limit: int = 25, cursor: str | None = None
) -> tuple[list[str], str]:
    items, next_cursor = await SqlProjectListQuery(session).list_for_org(
        org_id, limit=limit, cursor=cursor
    )
    return [i.key for i in items], next_cursor


async def test_lists_the_orgs_projects_alphabetically_by_key(db_session: AsyncSession) -> None:
    org_id = await _org_with(db_session, "WEB", "API", "OPS")
    elsewhere = await _org_with(db_session, "ZZ")

    assert await _keys(db_session, org_id) == (["API", "OPS", "WEB"], "")
    assert await _keys(db_session, elsewhere) == (["ZZ"], "")
    assert await _keys(db_session, uuid.uuid4()) == ([], "")


async def test_each_item_has_the_id_org_key_and_name(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    project = await insert_project(db_session, org.id, "API", "Public API")

    items, _ = await SqlProjectListQuery(db_session).list_for_org(org.id, limit=25, cursor=None)

    assert items == [ProjectListItem(project.id, org.id, "API", "Public API")]


async def test_walks_the_pages_without_overlap_or_gaps(db_session: AsyncSession) -> None:
    org_id = await _org_with(db_session, "EE", "BB", "DD", "AA", "CC")

    pages: list[list[str]] = []
    cursor: str | None = None
    while True:
        keys, next_cursor = await _keys(db_session, org_id, limit=2, cursor=cursor)
        pages.append(keys)
        if not next_cursor:
            break
        cursor = next_cursor

    assert pages == [["AA", "BB"], ["CC", "DD"], ["EE"]]


async def test_a_page_that_ends_exactly_at_the_last_project_has_no_next_cursor(
    db_session: AsyncSession,
) -> None:
    org_id = await _org_with(db_session, "AA", "BB")

    assert await _keys(db_session, org_id, limit=2) == (["AA", "BB"], "")


@pytest.mark.parametrize(
    "cursor",
    [
        "%%%garbage",  # not base64
        "bm90LWpzb24",  # base64, not JSON
        "WzFd",  # JSON, but a number and not a string
        encode_cursor(["AA", "BB"]),  # more than one value
    ],
)
async def test_rejects_a_cursor_it_could_not_have_issued(
    db_session: AsyncSession, cursor: str
) -> None:
    org_id = await _org_with(db_session, "AA")

    with pytest.raises(DomainValidationError) as rejected:
        await _keys(db_session, org_id, cursor=cursor)

    assert rejected.value.code == "invalid_cursor"


async def test_deleted_projects_are_not_listed_and_do_not_break_the_pages(
    db_session: AsyncSession,
) -> None:
    """A Core select skips the ORM soft-delete listener, so the query must filter by hand."""
    org_id = await _org_with(db_session, "API", "OPS", "WEB")
    await db_session.execute(
        update(projects)
        .where(projects.c.org_id == org_id, projects.c.key == "OPS")
        .values(deleted_at=datetime.now(UTC))
    )

    first, cursor = await _keys(db_session, org_id, limit=1)
    second, last = await _keys(db_session, org_id, limit=1, cursor=cursor)

    assert (first, second, last) == (["API"], ["WEB"], "")
