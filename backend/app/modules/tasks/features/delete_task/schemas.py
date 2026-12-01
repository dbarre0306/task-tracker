import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class TasksDeleteRequest(RpcRequest):
    task_id: uuid.UUID


class TasksDeleteResponse(OkResponse):
    pass
