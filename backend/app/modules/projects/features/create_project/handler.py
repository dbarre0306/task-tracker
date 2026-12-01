import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class CreateProject:
    org_id: uuid.UUID
    name: str
    key: str


async def record_project_created(
    uow: CreateProjectUnitOfWork, actor: Actor, project: Project
) -> None:
    """Audit that the actor created the project."""
    await uow.record_entry(
        org_id=project.org_id,
        actor_id=actor.user_id,
        action="project.created",
        entity_type="project",
        entity_id=project.id,
        changes={"after": {"key": project.key, "name": project.name}},
    )


async def handle(cmd: CreateProject, actor: Actor, uow: CreateProjectUnitOfWork) -> Project:
    """Create the project in the org, audited."""
    await authorize(uow, actor, Action.PROJECT_WRITE, org_id=cmd.org_id)
    project = Project(org_id=cmd.org_id, key=cmd.key, name=cmd.name)
    await uow.projects.add(project)
    await record_project_created(uow, actor, project)
    return project
