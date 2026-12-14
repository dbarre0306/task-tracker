import uuid
from dataclasses import dataclass

from app.modules.tags.domain.tag import Tag
from app.modules.tags.features.find_tags.unit_of_work import FindTagsUnitOfWork


@dataclass(frozen=True)
class FindTags:
    team_id: uuid.UUID
    tag_ids: frozenset[uuid.UUID]


async def handle(cmd: FindTags, uow: FindTagsUnitOfWork) -> list[Tag]:
    """Those of the ids that are the team's tags, active or not; any other id is left out."""
    return await uow.tags.in_team(cmd.team_id, cmd.tag_ids)
