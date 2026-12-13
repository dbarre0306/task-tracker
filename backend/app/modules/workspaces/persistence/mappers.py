from app.modules.workspaces.domain.workspace import Workspace
from app.modules.workspaces.persistence.tables import workspaces
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the workspaces module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Workspace, workspaces)
