import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class CommentsDeleteRequest(RpcRequest):
    comment_id: uuid.UUID


class CommentsDeleteResponse(OkResponse):
    pass
