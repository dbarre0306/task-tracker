import uuid
from dataclasses import dataclass

from app.modules.users.features.count_users.unit_of_work import CountUsersUnitOfWork


@dataclass(frozen=True)
class CountUsers:
    workspace_id: uuid.UUID


async def handle(cmd: CountUsers, uow: CountUsersUnitOfWork) -> int:
    """How many users the workspace has, inactive ones included."""
    return await uow.users.count_in_workspace(cmd.workspace_id)
