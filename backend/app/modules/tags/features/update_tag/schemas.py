import uuid
from typing import Annotated, Self

from pydantic import BaseModel, StringConstraints, field_validator, model_validator

from app.modules.tags.domain.tag import TagColor
from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

TagName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30), Polite
]

EDITABLE = ("name", "color", "is_active")


class TagsUpdateRequest(RpcRequest):
    """Only the fields sent are changed; at least one must be sent, and none may be null."""

    tag_id: uuid.UUID
    name: TagName | None = None
    color: TagColor | None = None
    is_active: bool | None = None

    @field_validator(*EDITABLE, mode="before")
    @classmethod
    def not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Leave the field out to keep it; it cannot be null.")
        return value

    @model_validator(mode="after")
    def changes_something(self) -> Self:
        if not self.model_fields_set & set(EDITABLE):
            raise ValueError("Send at least one of name, color or is_active.")
        return self


class TagOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool


class TagsUpdateResponse(OkResponse):
    tag: TagOut
