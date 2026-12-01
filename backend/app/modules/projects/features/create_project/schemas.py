import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.shared.http.rpc import OkResponse, RpcRequest

ProjectName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
ProjectKey = Annotated[str, Field(min_length=1, max_length=6)]


class ProjectsCreateRequest(RpcRequest):
    org_id: uuid.UUID
    name: ProjectName
    key: ProjectKey


class ProjectOut(BaseModel):
    id: uuid.UUID
    org_id: uuid.UUID
    key: str
    name: str


class ProjectsCreateResponse(OkResponse):
    project: ProjectOut
