import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.rename_project.unit_of_work import RenameProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class RenameProject:
    org_id: uuid.UUID
    key: str
    name: str


async def record_project_renamed(
    uow: RenameProjectUnitOfWork, actor: Actor, project: Project, previous_name: str
) -> None:
    """Audit that the actor changed the project's name from the previous one to its name."""
    await uow.record_entry(
        org_id=project.org_id,
        actor_id=actor.user_id,
        action="project.renamed",
        entity_type="project",
        entity_id=project.id,
        changes={
            "key": project.key,
            "before": {"name": previous_name},
            "after": {"name": project.name},
        },
    )


async def handle(cmd: RenameProject, actor: Actor, uow: RenameProjectUnitOfWork) -> Project:
    """Give the org's project with this key a new name, audited when the name actually changes.

    `NotFound` if the org has no such project.
    """
    await authorize(uow, actor, Action.PROJECT_WRITE, org_id=cmd.org_id)
    project = await uow.projects.get_by_key(cmd.org_id, cmd.key)
    if project is None:
        raise NotFound("project")
    previous_name = project.name
    project.name = cmd.name
    if previous_name != cmd.name:
        await record_project_renamed(uow, actor, project, previous_name)
    return project
