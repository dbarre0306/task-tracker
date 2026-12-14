import uuid

from app.modules.projects.features.create_project.handler import CreateProject, handle
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor


async def create_project(
    uow: UnitOfWork, actor_id: uuid.UUID, team_id: uuid.UUID, name: str, key: str
) -> uuid.UUID:
    """Create the project in the team, as `projects.create` does for the actor, in the caller's
    transaction; return its id. Never commits."""
    cmd = CreateProject(team_id, name, key)
    project = await handle(cmd, Actor(actor_id), uow.derive(CreateProjectUnitOfWork))
    return project.id
