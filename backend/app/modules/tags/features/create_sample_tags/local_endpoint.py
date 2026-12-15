import uuid

from pydantic import BaseModel, ConfigDict

from app.modules.tags.domain.tag import TagColor
from app.modules.tags.features.create_sample_tags.handler import (
    CreateSampleTags,
    SampleTag,
    handle,
)
from app.modules.tags.features.create_sample_tags.unit_of_work import CreateSampleTagsUnitOfWork
from app.modules.tags.shared.dto import TagDTO
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor

__all__ = ["SampleTagDTO", "TagDTO", "create_sample_tags"]


class SampleTagDTO(BaseModel):
    """One sample tag, as another module describes it."""

    model_config = ConfigDict(frozen=True)

    name: str
    color: TagColor
    is_active: bool = True


async def create_sample_tags(
    uow: UnitOfWork, actor_id: uuid.UUID, team_id: uuid.UUID, tags: list[SampleTagDTO]
) -> list[TagDTO]:
    """Add sample tags (some maybe inactive) to the team in the caller's transaction and return
    them in order. Never commits."""
    samples = [SampleTag(t.name, t.color, t.is_active) for t in tags]
    cmd = CreateSampleTags(team_id, samples)
    created = await handle(cmd, Actor(actor_id), uow.derive(CreateSampleTagsUnitOfWork))
    return [TagDTO.model_validate(t) for t in created]
