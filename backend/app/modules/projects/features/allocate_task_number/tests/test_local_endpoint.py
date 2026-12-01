import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.features.allocate_task_number.local_endpoint import allocate_task_number
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_organization, insert_project

pytestmark = pytest.mark.db


async def test_each_project_counts_its_own_numbers_from_one(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    api = await insert_project(db_session, org.id, key="API")
    web = await insert_project(db_session, org.id, key="WEB")
    uow = UnitOfWork(db_session)

    api_numbers = [await allocate_task_number(uow, api.id) for _ in range(3)]
    web_numbers = [await allocate_task_number(uow, web.id) for _ in range(2)]

    assert (api_numbers, web_numbers) == ([1, 2, 3], [1, 2])
