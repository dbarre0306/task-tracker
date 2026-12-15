import uuid

from pydantic import BaseModel

from app.shared.domain.permissions import Role
from app.shared.http.rpc import OkResponse, RpcRequest


class TeamsListMembersRequest(RpcRequest):
    """`team_id`, bound from the query string."""

    team_id: uuid.UUID


class TeamMemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None
    open_tasks: int
    """Their to-do and in-progress tasks in the team, which removing them or making them a
    viewer would leave unassigned."""


class TeamsListMembersResponse(OkResponse):
    members: list[TeamMemberOut]
