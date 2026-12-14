import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.queries.projects.list_projects.model import ProjectSort, SortDirection
from app.shared.http.rpc import OkResponse, RpcRequest

SEARCH_MAX = 200

SearchText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX)]


class ProjectsListRequest(RpcRequest):
    """The team, a search, the sort (default: by key, A to Z) and `limit` (1-100, default 25).

    `search` is matched, ignoring case, against the key and name; left out, every project shows.
    """

    team_id: uuid.UUID
    search: SearchText = ""
    sort: ProjectSort = ProjectSort.KEY
    dir: SortDirection = SortDirection.ASC
    limit: int = Field(default=25, ge=1, le=100)


class ProjectOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    key: str
    name: str


class ProjectsListResponse(OkResponse):
    projects: list[ProjectOut]
    has_more: bool
