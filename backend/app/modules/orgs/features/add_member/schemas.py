import uuid

from pydantic import BaseModel, Field

from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import ValidEmail


class OrgsAddMemberRequest(RpcRequest):
    org_id: uuid.UUID
    email: ValidEmail = Field(max_length=254)
    role: Role


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None


class OrgsAddMemberResponse(OkResponse):
    member: MemberOut
