import pytest
from pydantic import ValidationError

from app.config import Settings


def _settings() -> Settings:
    # Ignore any local .env so only the test's environment counts.
    return Settings(_env_file=None)


def test_retry_delays_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEBHOOK_RETRY_DELAYS", raising=False)

    assert _settings().webhook_retry_delays == [30, 120]


def test_retry_delays_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBHOOK_RETRY_DELAYS", "5, 5,5")

    assert _settings().webhook_retry_delays == [5, 5, 5]


@pytest.mark.parametrize("raw", ["", "5,,5", "x", "0", "-1", "5,0"])
def test_bad_retry_delays_fail_at_startup(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("WEBHOOK_RETRY_DELAYS", raw)

    with pytest.raises(ValidationError):
        _settings()


def test_allowed_hosts_default_to_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEBHOOK_ALLOWED_HOSTS", raising=False)

    assert _settings().webhook_allowed_hosts == []


def test_allowed_hosts_are_trimmed_and_lowercased(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBHOOK_ALLOWED_HOSTS", " Webhook-Receiver:8080 , ,localhost:9000")

    assert _settings().webhook_allowed_hosts == ["webhook-receiver:8080", "localhost:9000"]


def test_empty_allowed_hosts_allow_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBHOOK_ALLOWED_HOSTS", "")

    assert _settings().webhook_allowed_hosts == []


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_plain_database_url_gets_the_asyncpg_driver(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    # Railway's Postgres hands out `postgresql://` URLs; the app talks to it through asyncpg.
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://u:p@db.railway.internal:5432/railway")

    assert _settings().database_url == "postgresql+asyncpg://u:p@db.railway.internal:5432/railway"


def test_database_url_with_a_driver_is_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@db:5432/tracker")

    assert _settings().database_url == "postgresql+asyncpg://u:p@db:5432/tracker"
