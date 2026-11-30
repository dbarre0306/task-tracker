import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.modules.orgs.features.create_org import unit_of_work
from app.persistence.session import get_sessionmaker
from app.shared.domain.errors import DomainValidationError
from tests.helpers.http import register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_orgs")]


async def _count(sql: str, **params: object) -> int:
    async with get_sessionmaker()() as session:
        return int((await session.execute(text(sql), params)).scalar_one())


async def test_audit_failure_rolls_back_org_and_membership(
    db_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = await register_and_login(db_client)
    slug = f"org-{uuid.uuid4().hex[:12]}"

    async def failing_record_entry(*args: object, **kwargs: object) -> None:
        raise DomainValidationError("audit_failed", "x")

    monkeypatch.setattr(unit_of_work, "record_entry", failing_record_entry)
    r = await db_client.post(
        "/api/orgs.create", json={"name": "Acme", "slug": slug}, headers=user.headers
    )

    assert r.status_code == 409
    assert r.json()["error"] == "audit_failed"
    assert await _count("SELECT count(*) FROM organizations WHERE slug = :s", s=slug) == 0
    assert await _count("SELECT count(*) FROM memberships WHERE user_id = :u", u=user.id) == 0
    assert await _count("SELECT count(*) FROM audit_log") == 0


async def test_success_writes_org_owner_membership_and_audit_together(
    db_client: AsyncClient,
) -> None:
    user = await register_and_login(db_client)
    slug = f"org-{uuid.uuid4().hex[:12]}"
    r = await db_client.post(
        "/api/orgs.create", json={"name": "Acme", "slug": slug}, headers=user.headers
    )
    assert r.status_code == 200
    org_id = r.json()["org"]["id"]

    assert await _count("SELECT count(*) FROM organizations WHERE slug = :s", s=slug) == 1
    assert (
        await _count(
            "SELECT count(*) FROM memberships "
            "WHERE user_id = :u AND org_id = :o AND role = 'owner'",
            u=user.id,
            o=uuid.UUID(org_id),
        )
        == 1
    )
    assert (
        await _count(
            "SELECT count(*) FROM audit_log WHERE org_id = :o AND action = 'org.created'",
            o=uuid.UUID(org_id),
        )
        == 1
    )


async def test_concurrent_create_same_slug_yields_one_winner(db_client: AsyncClient) -> None:
    first = await register_and_login(db_client)
    second = await register_and_login(db_client)
    slug = f"org-{uuid.uuid4().hex[:12]}"
    body = {"name": "Acme", "slug": slug}

    responses = await asyncio.gather(
        db_client.post("/api/orgs.create", json=body, headers=first.headers),
        db_client.post("/api/orgs.create", json=body, headers=second.headers),
    )

    assert sorted(r.status_code for r in responses) == [200, 409]
    loser = next(r for r in responses if r.status_code == 409)
    assert loser.json()["error"] == "slug_taken"
    assert await _count("SELECT count(*) FROM organizations WHERE slug = :s", s=slug) == 1
    assert await _count("SELECT count(*) FROM memberships") == 1
    assert await _count("SELECT count(*) FROM audit_log") == 1
