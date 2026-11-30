import uuid

from pydantic import BaseModel

from app.shared.http.rpc import OkResponse, RpcRequest


class OrgsInfoRequest(RpcRequest):
    """`org_id`, bound from the query string."""

    org_id: uuid.UUID


class OrgInfo(BaseModel):
    id: uuid.UUID
    name: str
    slug: str


class OrgsInfoResponse(OkResponse):
    org: OrgInfo
