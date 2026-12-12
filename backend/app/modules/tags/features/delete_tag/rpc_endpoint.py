from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.tags.features.delete_tag import handler
from app.modules.tags.features.delete_tag.schemas import TagsDeleteRequest, TagsDeleteResponse
from app.modules.tags.features.delete_tag.unit_of_work import DeleteTagUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tags.delete", response_model=TagsDeleteResponse)
async def tags_delete(
    body: TagsDeleteRequest,
    uow: DeleteTagUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    deleted_at: datetime = Depends(now),
) -> TagsDeleteResponse:
    await handler.handle(handler.DeleteTag(body.tag_id, deleted_at), actor, uow)
    return TagsDeleteResponse()
