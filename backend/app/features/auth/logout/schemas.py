from app.shared.http.rpc import OkResponse, RpcRequest


class AuthLogoutRequest(RpcRequest):
    """Empty body: the refresh token travels in the HttpOnly cookie."""


class AuthLogoutResponse(OkResponse):
    pass
