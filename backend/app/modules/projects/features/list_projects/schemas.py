import uuid

from pydantic import BaseModel

from app.shared.http.pagination import PagedRequest, ResponseMetadata
from app.shared.http.rpc import OkResponse


class ProjectsListRequest(PagedRequest):
    """`org_id`, `cursor` and `limit` (1-100, default 25), bound from the query string."""

    org_id: uuid.UUID


class ProjectOut(BaseModel):
    id: uuid.UUID
    org_id: uuid.UUID
    key: str
    name: str


class ProjectsListResponse(OkResponse):
    projects: list[ProjectOut]
    response_metadata: ResponseMetadata
