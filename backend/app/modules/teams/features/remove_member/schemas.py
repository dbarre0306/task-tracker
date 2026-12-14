import uuid

from app.shared.http.rpc import OkResponse, RpcRequest


class TeamsRemoveMemberRequest(RpcRequest):
    team_id: uuid.UUID
    user_id: uuid.UUID


class TeamsRemoveMemberResponse(OkResponse):
    pass
