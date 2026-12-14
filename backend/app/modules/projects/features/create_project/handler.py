import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class CreateProject:
    team_id: uuid.UUID
    name: str
    key: str


async def record_project_created(
    uow: CreateProjectUnitOfWork, actor: Actor, project: Project
) -> None:
    """Audit that the actor created the project."""
    await uow.record_entry(
        team_id=project.team_id,
        actor_id=actor.user_id,
        action="project.created",
        entity_type="project",
        entity_id=project.id,
        changes={"after": {"key": project.key, "name": project.name}},
    )


async def handle(cmd: CreateProject, actor: Actor, uow: CreateProjectUnitOfWork) -> Project:
    """Create the project in the team, audited."""
    await uow.authorize(actor, Action.PROJECT_WRITE, team_id=cmd.team_id)
    project = Project(team_id=cmd.team_id, key=cmd.key, name=cmd.name)
    await uow.projects.add(project)
    await record_project_created(uow, actor, project)
    return project
