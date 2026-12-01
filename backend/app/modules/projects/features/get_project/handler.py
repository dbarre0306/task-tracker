import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.get_project.unit_of_work import GetProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetProject:
    org_id: uuid.UUID
    key: str


async def handle(cmd: GetProject, actor: Actor, uow: GetProjectUnitOfWork) -> Project:
    """The org's project with this key; `NotFound` if the org has none."""
    await authorize(uow, actor, Action.ORG_READ, org_id=cmd.org_id)
    project = await uow.projects.get_by_key(cmd.org_id, cmd.key)
    if project is None:
        raise NotFound("project")
    return project
