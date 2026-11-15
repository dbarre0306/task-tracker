"""App-level wiring: map every module's entities onto its tables."""

import app.persistence.soft_delete  # noqa: F401  (registers the soft-delete ORM listener)
from app.modules.auth.persistence.mappers import start_mappers as start_auth_mappers
from app.modules.users.persistence.mappers import start_mappers as start_users_mappers


def start_mappers() -> None:
    """Idempotently map every module's entities."""
    start_users_mappers()
    start_auth_mappers()
