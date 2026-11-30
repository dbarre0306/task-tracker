import uuid

from pydantic import BaseModel

from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest


class OrgsChangeMemberRoleRequest(RpcRequest):
    org_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role


class OrgsChangeMemberRoleResponse(OkResponse):
    member: MemberOut
