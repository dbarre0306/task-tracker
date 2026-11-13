from pydantic import Field

from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import UserOut, ValidEmail


class AuthLoginRequest(RpcRequest):
    email: ValidEmail = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class AuthLoginResponse(OkResponse):
    access_token: str
    user: UserOut
