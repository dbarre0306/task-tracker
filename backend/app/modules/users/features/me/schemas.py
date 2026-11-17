from pydantic import BaseModel

from app.shared.http.rpc import OkResponse, RpcRequest
from app.shared.http.schemas import UserOut


class UsersMeRequest(RpcRequest):
    pass


class MembershipOut(BaseModel):
    """Placeholder; S2 adds project membership fields."""


class UsersMeResponse(OkResponse):
    user: UserOut
    memberships: list[MembershipOut]
