from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.orgs.shared.schemas import OrgOut
from app.shared.http.rpc import OkResponse, RpcRequest

OrgName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
OrgSlug = Annotated[str, Field(min_length=3, max_length=40, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]


class OrgsCreateRequest(RpcRequest):
    name: OrgName
    slug: OrgSlug


class OrgsCreateResponse(OkResponse):
    org: OrgOut
