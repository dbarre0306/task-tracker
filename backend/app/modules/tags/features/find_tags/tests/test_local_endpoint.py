import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.features.find_tags.local_endpoint import TagDTO, find_tags
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_organization, insert_tag

pytestmark = pytest.mark.db


async def test_finds_the_orgs_tags_among_the_ids_active_or_not(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    other = await insert_organization(db_session)
    bug = await insert_tag(db_session, org.id, "Bug")
    old = await insert_tag(db_session, org.id, "Old", is_active=False)
    foreign = await insert_tag(db_session, other.id, "Bug")
    await insert_tag(db_session, org.id, "Not asked for")

    found = await find_tags(
        UnitOfWork(db_session), org.id, [bug.id, old.id, foreign.id, uuid.uuid4()]
    )

    assert sorted(found, key=lambda t: t.name) == [
        TagDTO(id=bug.id, org_id=org.id, name="Bug", is_active=True),
        TagDTO(id=old.id, org_id=org.id, name="Old", is_active=False),
    ]


async def test_no_ids_find_nothing(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    await insert_tag(db_session, org.id)

    assert await find_tags(UnitOfWork(db_session), org.id, []) == []
