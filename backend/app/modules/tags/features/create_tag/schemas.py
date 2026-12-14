import uuid
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.modules.tags.domain.tag import TagColor
from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

TagName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30), Polite
]


class TagsCreateRequest(RpcRequest):
    team_id: uuid.UUID
    name: TagName
    color: TagColor


class TagOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool


class TagsCreateResponse(OkResponse):
    tag: TagOut
