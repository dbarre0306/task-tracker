"""Test-only HTTP helpers."""

import uuid
from dataclasses import dataclass

from httpx import AsyncClient


@dataclass(frozen=True)
class AuthedUser:
    id: uuid.UUID
    headers: dict[str, str]


async def register_and_login(client: AsyncClient) -> AuthedUser:
    """Register a fresh user through the API and return their id and bearer header."""
    email = f"{uuid.uuid4().hex}@example.com"
    creds = {"email": email, "password": "s3cretpass"}
    r = await client.post("/api/auth.register", json={**creds, "full_name": "Al"})
    assert r.status_code == 200
    user_id = uuid.UUID(r.json()["user"]["id"])
    r = await client.post("/api/auth.login", json=creds)
    assert r.status_code == 200
    return AuthedUser(user_id, {"Authorization": f"Bearer {r.json()['access_token']}"})
