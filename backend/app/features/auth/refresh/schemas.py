from app.shared.http.rpc import OkResponse, RpcRequest


class AuthRefreshRequest(RpcRequest):
    """Empty body: the refresh token travels in the HttpOnly cookie."""


class AuthRefreshResponse(OkResponse):
    access_token: str
