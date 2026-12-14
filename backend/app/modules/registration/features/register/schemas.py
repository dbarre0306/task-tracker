from typing import Annotated

from pydantic import Field, StringConstraints

from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import UserOut


class AuthRegisterRequest(RpcRequest):
    # Passwords are used exactly as typed (never stripped); the names are trimmed.
    password: str = Field(min_length=8, max_length=128)
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100), Polite
    ]
    # May contain spaces; it must read differently from every other workspace's name once
    # spaces, case and accents are ignored, and the visitor's email is made from it.
    workspace_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40), Polite
    ]


class AuthRegisterResponse(OkResponse):
    # `user.email` is the address the visitor signs in with, made from their name and workspace.
    user: UserOut
