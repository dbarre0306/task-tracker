import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.config import get_settings
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.errors import register_error_handlers
from app.shared.http.rate_limit import client_ip
from app.shared.security import create_access_token

NOW = datetime(2026, 1, 1, tzinfo=UTC)
USER_ID = uuid.uuid4()


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/whoami")
    async def whoami(actor: Actor = Depends(current_actor)) -> dict[str, str]:
        return {"user_id": str(actor.user_id)}

    app.dependency_overrides[now] = lambda: NOW
    with TestClient(app) as c:
        yield c


def _token(issued: datetime, ttl: timedelta = timedelta(minutes=15)) -> str:
    return create_access_token(USER_ID, issued, get_settings().jwt_secret, ttl)


def test_missing_header(client: TestClient) -> None:
    r = client.get("/whoami")
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


@pytest.mark.parametrize("header", ["Basic abc", "Bearer", "Bearer ", "Bearer garbage"])
def test_malformed_header(client: TestClient, header: str) -> None:
    r = client.get("/whoami", headers={"Authorization": header})
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_auth"


def test_expired(client: TestClient) -> None:
    tok = _token(NOW - timedelta(hours=1))
    r = client.get("/whoami", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 401
    assert r.json()["error"] == "token_expired"


def test_valid(client: TestClient) -> None:
    r = client.get("/whoami", headers={"Authorization": f"Bearer {_token(NOW)}"})
    assert r.status_code == 200
    assert r.json() == {"user_id": str(USER_ID)}


def _request(headers: dict[str, str]) -> Request:
    return Request(
        {
            "type": "http",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
            "client": ("10.0.0.1", 1234),
        }
    )


def test_client_ip_ignores_forwarded_when_untrusted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "trust_forwarded_for", False)
    assert client_ip(_request({"X-Forwarded-For": "1.2.3.4"})) == "10.0.0.1"


def test_client_ip_first_forwarded_when_trusted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "trust_forwarded_for", True)
    assert client_ip(_request({"X-Forwarded-For": "1.2.3.4, 5.6.7.8"})) == "1.2.3.4"
    assert client_ip(_request({})) == "10.0.0.1"
