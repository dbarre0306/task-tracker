import uuid

from pydantic import BaseModel

from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest


class OrgsListMembersRequest(RpcRequest):
    """`org_id`, bound from the query string."""

    org_id: uuid.UUID


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None


class OrgsListMembersResponse(OkResponse):
    members: list[MemberOut]
