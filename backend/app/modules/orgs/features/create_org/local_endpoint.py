import uuid

from app.modules.orgs.features.create_org.handler import CreateOrg, handle
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor


async def create_org(uow: UnitOfWork, owner_id: uuid.UUID, name: str, slug: str) -> uuid.UUID:
    """Create the org in the owner's workspace, owned by them and audited, in the caller's
    transaction; return its id. Never commits."""
    result = await handle(CreateOrg(name, slug), Actor(owner_id), uow.derive(CreateOrgUnitOfWork))
    return result.org.id
