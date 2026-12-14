import uuid

from app.modules.orgs.features.owns_an_org.handler import OwnsAnOrg, handle
from app.modules.orgs.features.owns_an_org.unit_of_work import OwnsAnOrgUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def owns_an_org(uow: UnitOfWork, user_id: uuid.UUID) -> bool:
    """Whether the user owns at least one org, in the caller's transaction; never commits."""
    return await handle(OwnsAnOrg(user_id), uow.derive(OwnsAnOrgUnitOfWork))
