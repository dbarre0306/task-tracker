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
    # version_id_col makes every UPDATE check and bump `version`, so a write based on a stale read
    # matches no row and fails with StaleDataError (see SqlTaskRepository.save).
    mapper_registry.map_imperatively(Task, tasks, version_id_col=tasks.c.version)
