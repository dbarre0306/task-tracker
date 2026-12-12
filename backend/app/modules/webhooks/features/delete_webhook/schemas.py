import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class WebhooksDeleteRequest(RpcRequest):
    webhook_id: uuid.UUID


class WebhooksDeleteResponse(OkResponse):
    pass
