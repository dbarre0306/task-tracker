from typing import Annotated

from pydantic import StringConstraints

from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import UserOut


class UsersCreateRequest(RpcRequest):
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100), Polite
    ]


class UsersCreateResponse(OkResponse):
    # `user.email` is the address they sign in with, made from their name and the workspace;
    # their password is the creator's.
    user: UserOut
