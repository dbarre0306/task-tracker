from app.modules.projects.domain.project import Project
from app.modules.projects.persistence.tables import projects
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the projects module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Project, projects)
