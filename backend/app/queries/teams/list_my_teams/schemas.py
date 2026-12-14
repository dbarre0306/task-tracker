import uuid

from pydantic import BaseModel

from app.shared.domain.permissions import Role
from app.shared.http.pagination import PagedRequest, ResponseMetadata
from app.shared.http.rpc import OkResponse


class TeamsListRequest(PagedRequest):
    """`cursor` and `limit` (1-100, default 25), bound from the query string."""


class TeamOut(BaseModel):
    """A team and the caller's role in it."""

    id: uuid.UUID
    name: str
    slug: str
    role: Role


class TeamsListResponse(OkResponse):
    teams: list[TeamOut]
    response_metadata: ResponseMetadata
