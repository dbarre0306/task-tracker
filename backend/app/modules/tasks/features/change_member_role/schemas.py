import uuid

from pydantic import BaseModel

from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest


class TeamsChangeMemberRoleRequest(RpcRequest):
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None


class TeamsChangeMemberRoleResponse(OkResponse):
    member: MemberOut
    unassigned_tasks: int
    """How many of their open tasks in the team were left with no assignee (a viewer's)."""
