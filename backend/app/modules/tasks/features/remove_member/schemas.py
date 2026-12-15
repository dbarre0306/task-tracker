import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class TeamsRemoveMemberRequest(RpcRequest):
    team_id: uuid.UUID
    user_id: uuid.UUID


class TeamsRemoveMemberResponse(OkResponse):
    unassigned_tasks: int
    """How many of their open tasks in the team were left with no assignee."""
