from app.modules.comments.domain.comment import Comment
from app.modules.comments.persistence.tables import comments
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the comments module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Comment, comments)
