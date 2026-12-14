import uuid
from typing import Annotated

from pydantic import StringConstraints

from app.shared.http.rpc import OkResponse, RpcRequest


class ProjectsDeleteRequest(RpcRequest):
    """The key only names the project; it is not format-checked."""

    team_id: uuid.UUID
    key: Annotated[str, StringConstraints(min_length=1, max_length=6)]


class ProjectsDeleteResponse(OkResponse):
    pass
