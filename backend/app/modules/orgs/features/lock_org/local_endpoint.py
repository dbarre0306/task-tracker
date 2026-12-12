import uuid

from app.modules.orgs.features.lock_org.handler import LockOrg, handle
from app.modules.orgs.features.lock_org.unit_of_work import LockOrgUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def lock_org(uow: UnitOfWork, org_id: uuid.UUID) -> bool:
    """Call from another module with the caller's unit of work; never commits."""
    return await handle(LockOrg(org_id), uow.derive(LockOrgUnitOfWork))
