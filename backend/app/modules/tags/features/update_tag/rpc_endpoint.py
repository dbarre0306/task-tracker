from fastapi import APIRouter, Depends

from app.modules.tags.domain.tag import TagEdits
from app.modules.tags.features.update_tag import handler
from app.modules.tags.features.update_tag.schemas import (
    TagOut,
    TagsUpdateRequest,
    TagsUpdateResponse,
)
from app.modules.tags.features.update_tag.unit_of_work import UpdateTagUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tags.update", response_model=TagsUpdateResponse)
async def tags_update(
    body: TagsUpdateRequest,
    uow: UpdateTagUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TagsUpdateResponse:
    edits = TagEdits(name=body.name, color=body.color, is_active=body.is_active)
    tag = await handler.handle(handler.UpdateTag(body.tag_id, edits), actor, uow)
    return TagsUpdateResponse(tag=TagOut.model_validate(tag, from_attributes=True))
