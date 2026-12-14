import uuid
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.shared.http.rpc import OkResponse, RpcRequest


class ProjectsGetRequest(RpcRequest):
    """`team_id` and `key`, bound from the query string.

    The key is not format-checked: a key nobody could have created is simply not found.
    """

    team_id: uuid.UUID
    key: Annotated[str, StringConstraints(min_length=1, max_length=6)]


class ProjectOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    key: str
    name: str


class ProjectsGetResponse(OkResponse):
    project: ProjectOut
