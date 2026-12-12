import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class TagsDeleteRequest(RpcRequest):
    tag_id: uuid.UUID


class TagsDeleteResponse(OkResponse):
    pass
