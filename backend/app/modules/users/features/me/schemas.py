from app.shared.http.rpc import OkResponse
from app.shared.http.schemas import UserOut


class UsersMeResponse(OkResponse):
    user: UserOut
