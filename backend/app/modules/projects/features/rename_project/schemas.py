import uuid
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

ProjectName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80), Polite
]


class ProjectsRenameRequest(RpcRequest):
    """The key only names the project; it is not format-checked and never changes."""

    team_id: uuid.UUID
    key: Annotated[str, StringConstraints(min_length=1, max_length=6)]
    name: ProjectName


class ProjectOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    key: str
    name: str


class ProjectsRenameResponse(OkResponse):
    project: ProjectOut
