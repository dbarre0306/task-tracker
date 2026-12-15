from functools import lru_cache
from typing import Annotated, Any

from pydantic import BeforeValidator, PositiveInt
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def split_commas(value: Any) -> Any:
    """Read `a, b,c` from the environment as `["a", "b", "c"]` (other inputs pass through)."""
    if isinstance(value, str):
        return [item.strip() for item in value.split(",")]
    return value


# A list given in the environment as comma-separated values rather than JSON. Empty items are
# kept, so a typo like `5,,5` fails validation instead of being silently dropped.
CommaSeparated = Annotated[list[PositiveInt], NoDecode, BeforeValidator(split_commas)]


def host_ports(value: Any) -> Any:
    """`host:port` entries, trimmed and lowercased, empty ones dropped (`a:1, ,B:2` is two)."""
    if isinstance(value, str):
        value = split_commas(value)
    if isinstance(value, list):
        return [item.strip().lower() for item in value if item.strip()]
    return value


HostPorts = Annotated[list[str], NoDecode, BeforeValidator(host_ports)]

PLAIN_POSTGRES_SCHEMES = ("postgres://", "postgresql://")


def with_asyncpg_driver(value: Any) -> Any:
    """`postgresql://…` (as hosts like Railway hand it out) as `postgresql+asyncpg://…`."""
    if isinstance(value, str) and value.startswith(PLAIN_POSTGRES_SCHEMES):
        return "postgresql+asyncpg://" + value.split("://", 1)[1]
    return value


AsyncpgUrl = Annotated[str, BeforeValidator(with_asyncpg_driver)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: AsyncpgUrl = "postgresql+asyncpg://tracker:tracker@localhost:5432/tracker"
    test_database_url: str = "postgresql+asyncpg://tracker:tracker@localhost:5432/tracker_test"
    jwt_secret: str = "change-me"
    jwt_access_ttl_minutes: int = 15
    jwt_refresh_ttl_days: int = 7
    trust_forwarded_for: bool = False
    cookie_secure: bool = False
    log_level: str = "INFO"
    cors_origins: list[str] = []
    # Seconds to wait before each retry of a failed webhook delivery; one retry per value.
    webhook_retry_delays: CommaSeparated = [30, 120]
    # Demo only: exact `host:port`s webhooks may reach despite the private-address rules, e.g.
    # `webhook-receiver:8080`. Leave unset in real use.
    webhook_allowed_hosts: HostPorts = []


@lru_cache
def get_settings() -> Settings:
    return Settings()
