from app.modules.tags.domain.tag import Tag
from app.modules.tags.persistence.tables import tags
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the tags module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Tag, tags)
