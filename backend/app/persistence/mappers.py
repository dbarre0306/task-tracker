"""Imperative mapping of shared domain entities onto tables (registry.map_imperatively).

Each entity is a DDD aggregate root: map foreign keys as plain ID columns and never add a
relationship() to another root.
"""

from sqlalchemy.orm import registry

from app.persistence.tables import metadata, password_credentials, refresh_tokens, users
from app.shared.domain.entities.password_credential import PasswordCredential
from app.shared.domain.entities.refresh_token import RefreshToken
from app.shared.domain.entities.user import User

mapper_registry = registry(metadata=metadata)

_started = False


def start_mappers() -> None:
    """Idempotently map every domain entity. Mappings are added story by story."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(User, users)
    mapper_registry.map_imperatively(PasswordCredential, password_credentials)
    mapper_registry.map_imperatively(RefreshToken, refresh_tokens)
