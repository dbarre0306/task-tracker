from typing import Any

from pydantic import ConfigDict

from app.shared.http.rpc import OkResponse, RpcRequest


class ApiTestRequest(RpcRequest):
    """`api.test` echoes any JSON object, so (unlike other methods) extra fields are allowed."""

    model_config = ConfigDict(extra="allow")


class ApiTestResponse(OkResponse):
    args: dict[str, Any]
