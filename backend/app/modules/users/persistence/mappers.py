from app.modules.users.domain.user import User
from app.modules.users.persistence.tables import users
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the users module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(User, users)
