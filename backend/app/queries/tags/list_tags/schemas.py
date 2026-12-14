import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.modules.tags.domain.tag import TagColor
from app.queries.tags.list_tags.model import ActiveFilter, SortDirection, TagSort
from app.shared.http.rpc import OkResponse, RpcRequest

SEARCH_MAX = 200

SearchText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX)]


class TagsListRequest(RpcRequest):
    """The team, a search, a state, the sort (default: by name, A to Z) and `limit` (1-100,
    default 25).

    `search` is matched, ignoring case, against the name; left out, every tag shows. `active`
    keeps all tags (default), only active or only inactive ones.
    """

    team_id: uuid.UUID
    search: SearchText = ""
    active: ActiveFilter = ActiveFilter.ALL
    sort: TagSort = TagSort.NAME
    dir: SortDirection = SortDirection.ASC
    limit: int = Field(default=25, ge=1, le=100)


class TagListItemOut(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool
    task_count: int
    """Live tasks that have the tag: what deleting it would take it off."""


class TagsListResponse(OkResponse):
    tags: list[TagListItemOut]
    has_more: bool
