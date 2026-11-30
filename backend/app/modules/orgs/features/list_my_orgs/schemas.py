from app.modules.orgs.shared.schemas import OrgOut
from app.shared.http.pagination import PagedRequest, ResponseMetadata
from app.shared.http.rpc import OkResponse


class OrgsListRequest(PagedRequest):
    """`cursor` and `limit` (1-100, default 25), bound from the query string."""


class OrgsListResponse(OkResponse):
    orgs: list[OrgOut]
    response_metadata: ResponseMetadata
