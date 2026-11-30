import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class OrgsRemoveMemberRequest(RpcRequest):
    org_id: uuid.UUID
    user_id: uuid.UUID


class OrgsRemoveMemberResponse(OkResponse):
    pass
