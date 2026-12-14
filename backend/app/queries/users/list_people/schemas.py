import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest

SEARCH_MAX = 200

SearchText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX)]


class UsersListRequest(RpcRequest):
    """A search and `limit` (1-100, default 50), bound from the query string.

    `search` is matched, ignoring case, against the name and email; left out, everyone shows.
    """

    search: SearchText = ""
    limit: int = Field(default=50, ge=1, le=100)


class PersonTeamOut(BaseModel):
    team_id: uuid.UUID
    name: str
    slug: str
    role: Role


class PersonOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    teams: list[PersonTeamOut]
    """The teams they are in, by name, with their role in each."""


class UsersListResponse(OkResponse):
    people: list[PersonOut]
    """The people of the caller's workspace, by name."""
    has_more: bool
    """More people match: narrow the search (or raise `limit`) to see them."""
    people_count: int
    """How many people the workspace has, whatever the search (inactive ones too)."""
    people_limit: int
    """How many people a workspace may have; `users.create` refuses past it."""
