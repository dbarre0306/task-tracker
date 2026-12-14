from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.tags.list_tags import handler
from app.queries.tags.list_tags.schemas import TagListItemOut, TagsListRequest, TagsListResponse
from app.queries.tags.list_tags.unit_of_work import ListTagsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "tags.list", response_model=TagsListResponse)
async def tags_list(
    params: Annotated[TagsListRequest, Query()],
    uow: ListTagsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TagsListResponse:
    cmd = handler.ListTags(
        params.team_id, params.search, params.active, params.sort, params.dir, params.limit
    )
    page = await handler.handle(cmd, actor, uow)
    return TagsListResponse(
        tags=[TagListItemOut.model_validate(t, from_attributes=True) for t in page.tags],
        has_more=page.has_more,
    )
