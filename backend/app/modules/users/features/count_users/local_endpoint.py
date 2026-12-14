import uuid

from app.modules.users.features.count_users.handler import CountUsers, handle
from app.modules.users.features.count_users.unit_of_work import CountUsersUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def count_users(uow: UnitOfWork, workspace_id: uuid.UUID) -> int:
    """How many users the workspace has, in the caller's transaction; never commits."""
    return await handle(CountUsers(workspace_id), uow.derive(CountUsersUnitOfWork))
