import pytest
from httpx import AsyncClient


async def test_healthz(client: AsyncClient) -> None:
    r = await client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


@pytest.mark.db
async def test_readyz(db_client: AsyncClient) -> None:
    r = await db_client.get("/readyz")
    assert r.status_code == 200
    assert r.json() == {"ok": True}
