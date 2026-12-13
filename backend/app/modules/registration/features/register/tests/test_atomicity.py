import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.modules.registration.features.register import unit_of_work
from app.persistence.session import get_sessionmaker
from app.shared.domain.errors import DomainValidationError

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_workspaces")]


async def test_a_failure_while_filling_the_workspace_leaves_nothing_behind(
    db_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def failing_create_sample_tasks(*args: object, **kwargs: object) -> int:
        raise DomainValidationError("boom", "x")

    monkeypatch.setattr(unit_of_work, "create_sample_tasks", failing_create_sample_tasks)
    body = {"full_name": "Dana Barre", "workspace_name": "Blue Harbor", "password": "s3cretpass"}

    r = await db_client.post("/api/auth.register", json=body)

    assert r.status_code == 409
    async with get_sessionmaker()() as session:
        for sql in (
            "SELECT count(*) FROM workspaces WHERE slug = 'blueharbor'",
            "SELECT count(*) FROM users WHERE email LIKE '%@blueharbor.test'",
            "SELECT count(*) FROM password_credentials WHERE email LIKE '%@blueharbor.test'",
        ):
            assert (await session.execute(text(sql))).scalar_one() == 0
