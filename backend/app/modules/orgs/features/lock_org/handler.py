import uuid
from dataclasses import dataclass

from app.modules.orgs.features.lock_org.unit_of_work import LockOrgUnitOfWork


@dataclass(frozen=True)
class LockOrg:
    org_id: uuid.UUID


async def handle(cmd: LockOrg, uow: LockOrgUnitOfWork) -> bool:
    """Row-lock the org until the transaction ends; False if there is no such org.

    `tags.create` takes it before counting the org's tags, so two creates can't both pass the
    cap. It is the first lock in the order org → project → membership → tasks.
    """
    return await uow.orgs.lock(cmd.org_id)
