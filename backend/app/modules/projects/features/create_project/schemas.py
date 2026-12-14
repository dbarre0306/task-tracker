import re
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, StringConstraints
from pydantic_core import PydanticCustomError

from app.shared.http.polite import Polite
from app.shared.http.rpc import OkResponse, RpcRequest

ProjectName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80), Polite
]
KEY_PATTERN = re.compile(r"[A-Z]{2,6}")
KEY_RULE = "A project key must be two to six capital letters, for example API."


def check_key_format(key: str) -> str:
    if KEY_PATTERN.fullmatch(key) is None:
        raise PydanticCustomError("invalid_project_key", KEY_RULE)
    return key


ProjectKey = Annotated[str, AfterValidator(check_key_format), Polite]


class ProjectsCreateRequest(RpcRequest):
    team_id: uuid.UUID
    name: ProjectName
    key: ProjectKey


class ProjectOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    key: str
    name: str


class ProjectsCreateResponse(OkResponse):
    project: ProjectOut
