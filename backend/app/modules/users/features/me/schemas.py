from pydantic import BaseModel

from app.shared.http.rpc import OkResponse
from app.shared.http.schemas import UserOut


class MembershipOut(BaseModel):
    """Placeholder; S2 adds project membership fields."""


class UsersMeResponse(OkResponse):
    user: UserOut
    memberships: list[MembershipOut]
