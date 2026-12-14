import uuid

from pydantic import BaseModel

from app.shared.http.rpc import OkResponse, RpcRequest


class TeamsInfoRequest(RpcRequest):
    """`team_id`, bound from the query string."""

    team_id: uuid.UUID


class TeamInfo(BaseModel):
    id: uuid.UUID
    name: str
    slug: str


class TeamsInfoResponse(OkResponse):
    team: TeamInfo
