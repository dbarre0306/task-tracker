import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class WebhooksEnableRequest(RpcRequest):
    webhook_id: uuid.UUID


class WebhooksEnableResponse(OkResponse):
    pass
