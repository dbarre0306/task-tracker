from typing import Annotated

from pydantic import ConfigDict, Field, StringConstraints

from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import UserOut, ValidEmail


class AuthRegisterRequest(RpcRequest):
    model_config = ConfigDict(extra="forbid")

    email: ValidEmail = Field(max_length=254)
    # Passwords are used exactly as typed (never stripped); only the name is trimmed.
    password: str = Field(min_length=8, max_length=128)
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]


class AuthRegisterResponse(OkResponse):
    user: UserOut
