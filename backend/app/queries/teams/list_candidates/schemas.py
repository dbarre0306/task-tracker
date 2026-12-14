import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.shared.http.rpc import OkResponse, RpcRequest

SEARCH_MAX = 200

SearchText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX)]


class TeamsListCandidatesRequest(RpcRequest):
    """The team, a search and `limit` (1-100, default 20), bound from the query string.

    `search` is matched, ignoring case, against the name and email; left out, everyone shows.
    """

    team_id: uuid.UUID
    search: SearchText = ""
    limit: int = Field(default=20, ge=1, le=100)


class CandidateOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str


class TeamsListCandidatesResponse(OkResponse):
    candidates: list[CandidateOut]
    """People of the team's workspace not in it yet, by name."""
    has_more: bool
    """More people match: narrow the search (or raise `limit`) to see them."""
