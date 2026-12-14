import uuid

from pydantic import BaseModel

from app.shared.http.rpc import OkResponse
from app.shared.http.schemas import UserOut


class WorkspaceOut(BaseModel):
    id: uuid.UUID
    name: str


class UsersMeResponse(OkResponse):
    user: UserOut
    workspace: WorkspaceOut
    """The workspace the user belongs to: every person and team they can see is in it."""
