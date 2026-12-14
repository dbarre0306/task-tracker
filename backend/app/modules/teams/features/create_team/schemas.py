from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.teams.shared.schemas import TeamOut
from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

TeamName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80), Polite
]
TeamSlug = Annotated[
    str, Field(min_length=3, max_length=40, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"), Polite
]


class TeamsCreateRequest(RpcRequest):
    name: TeamName
    slug: TeamSlug


class TeamsCreateResponse(OkResponse):
    team: TeamOut
