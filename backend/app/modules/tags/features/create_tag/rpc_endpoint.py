from fastapi import APIRouter, Depends

from app.modules.tags.features.create_tag import handler
from app.modules.tags.features.create_tag.schemas import (
    TagOut,
    TagsCreateRequest,
    TagsCreateResponse,
)
from app.modules.tags.features.create_tag.unit_of_work import CreateTagUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tags.create", response_model=TagsCreateResponse)
async def tags_create(
    body: TagsCreateRequest,
    uow: CreateTagUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TagsCreateResponse:
    cmd = handler.CreateTag(body.team_id, body.name, body.color)
    tag = await handler.handle(cmd, actor, uow)
    return TagsCreateResponse(
        tag=TagOut(
            id=tag.id,
            team_id=tag.team_id,
            name=tag.name,
            color=tag.color,
            is_active=tag.is_active,
        )
    )
