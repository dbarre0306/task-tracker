import pytest
from httpx import AsyncClient


@pytest.mark.db
async def test_readyz(db_client: AsyncClient) -> None:
    r = await db_client.get("/readyz")
    assert r.status_code == 200
    assert r.json() == {"ok": True}
