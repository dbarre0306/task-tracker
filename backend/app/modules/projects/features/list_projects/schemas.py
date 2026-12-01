import uuid

from pydantic import BaseModel

from app.shared.http.rpc import OkResponse, RpcRequest


class ProjectsListRequest(RpcRequest):
    """`org_id`, bound from the query string."""

    org_id: uuid.UUID


class ProjectOut(BaseModel):
    id: uuid.UUID
    org_id: uuid.UUID
    key: str
    name: str


class ProjectsListResponse(OkResponse):
    projects: list[ProjectOut]
