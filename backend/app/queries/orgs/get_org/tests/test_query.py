import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.queries.orgs.get_org.model import OrgDetail
from app.queries.orgs.get_org.query import SqlOrgDetailQuery
from tests.helpers.db import insert_organization

pytestmark = pytest.mark.db


async def test_returns_the_orgs_id_name_and_slug(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session, name="Acme", slug="acme")
    await insert_organization(db_session, name="Other", slug="other")

    found = await SqlOrgDetailQuery(db_session).get(org.id)

    assert found == OrgDetail(org.id, "Acme", "acme")


async def test_an_unknown_org_is_none(db_session: AsyncSession) -> None:
    assert await SqlOrgDetailQuery(db_session).get(uuid.uuid4()) is None
