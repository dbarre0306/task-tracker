from app.modules.tasks.domain.task import Task
from app.modules.tasks.persistence.tables import tasks
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the tasks module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Task, tasks)
