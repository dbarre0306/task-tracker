import uuid
from dataclasses import dataclass

from app.modules.orgs.features.owns_an_org.unit_of_work import OwnsAnOrgUnitOfWork


@dataclass(frozen=True)
class OwnsAnOrg:
    user_id: uuid.UUID


async def handle(cmd: OwnsAnOrg, uow: OwnsAnOrgUnitOfWork) -> bool:
    """The user owns at least one org. Users only join orgs of their own workspace, so this is
    the workspace-wide rule for who may create people (`users.create`)."""
    return await uow.memberships.owns_any_org(cmd.user_id)
