import uuid
from collections.abc import Collection

from app.modules.tags.features.find_tags.handler import FindTags, handle
from app.modules.tags.features.find_tags.unit_of_work import FindTagsUnitOfWork
from app.modules.tags.shared.dto import TagDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["TagDTO", "find_tags"]


async def find_tags(
    uow: UnitOfWork, team_id: uuid.UUID, tag_ids: Collection[uuid.UUID]
) -> list[TagDTO]:
    """Call from another module with the caller's unit of work; never commits.

    Those of `tag_ids` that are tags of the team, active or not; ids of no tag or of another team's
    tag are left out, so the caller can tell which ones it may not use.
    """
    tags = await handle(FindTags(team_id, frozenset(tag_ids)), uow.derive(FindTagsUnitOfWork))
    return [TagDTO.model_validate(t) for t in tags]
