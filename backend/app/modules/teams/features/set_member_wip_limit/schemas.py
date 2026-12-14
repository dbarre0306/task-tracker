import uuid

from pydantic import BaseModel, Field

from app.modules.teams.domain.membership import MAX_WIP_LIMIT, MIN_WIP_LIMIT
from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest


class TeamsSetMemberWipLimitRequest(RpcRequest):
    team_id: uuid.UUID
    user_id: uuid.UUID
    wip_limit: int | None = Field(
        ge=MIN_WIP_LIMIT,
        le=MAX_WIP_LIMIT,
        description="The most tasks the member may have in progress at once; null for no limit.",
    )


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None


class TeamsSetMemberWipLimitResponse(OkResponse):
    member: MemberOut
