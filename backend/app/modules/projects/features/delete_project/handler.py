import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.projects.domain.project import Project
from app.modules.projects.features.delete_project.unit_of_work import DeleteProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class DeleteProject:
    org_id: uuid.UUID
    key: str
    deleted_at: datetime


async def record_project_deleted(
    uow: DeleteProjectUnitOfWork, actor: Actor, project: Project
) -> None:
    """Audit that the actor deleted the project."""
    await uow.record_entry(
        org_id=project.org_id,
        actor_id=actor.user_id,
        action="project.deleted",
        entity_type="project",
        entity_id=project.id,
        changes={"before": {"key": project.key, "name": project.name}},
    )


async def handle(cmd: DeleteProject, actor: Actor, uow: DeleteProjectUnitOfWork) -> None:
    """Hide the org's project with this key (the row is kept), audited; `NotFound` if none.

    Already-deleted projects are filtered out of the lookup, so they are `NotFound` too.
    """
    await authorize(uow, actor, Action.PROJECT_DELETE, org_id=cmd.org_id)
    project = await uow.projects.get_by_key(cmd.org_id, cmd.key)
    if project is None:
        raise NotFound("project")
    project.deleted_at = cmd.deleted_at
    await record_project_deleted(uow, actor, project)
