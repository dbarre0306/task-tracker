from pydantic import ConfigDict, Field

from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import UserOut, ValidEmail


class AuthLoginRequest(RpcRequest):
    model_config = ConfigDict(extra="forbid")

    email: ValidEmail = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class AuthLoginResponse(OkResponse):
    access_token: str
    user: UserOut
