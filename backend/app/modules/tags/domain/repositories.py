import uuid
from collections.abc import Collection
from typing import Protocol

from app.modules.tags.domain.tag import Tag


class TagRepository(Protocol):
    async def add(self, tag: Tag) -> None:
        """Persist the tag; a name the team already uses (in any case) is `tag_name_taken`."""
        ...

    async def count_in_team(self, team_id: uuid.UUID) -> int:
        """How many tags the team has, inactive ones included."""
        ...

    async def get(self, tag_id: uuid.UUID) -> Tag | None:
        """The tag with this id, if there is one."""
        ...

    async def save(self, tag: Tag) -> None:
        """Write the tag's changes now; a name the team already uses on another tag (in any case)
        is `tag_name_taken`."""
        ...

    async def remove(self, tag: Tag) -> None:
        """Delete the tag for good; the database takes it off every task that has it."""
        ...

    async def in_team(self, team_id: uuid.UUID, tag_ids: Collection[uuid.UUID]) -> list[Tag]:
        """Those of `tag_ids` that are tags of the team; ids of no tag, or of another team's, are
        left out.

        The tags found are share-locked until the transaction ends, so none can be deleted
        before the caller puts it on a task; a tag deleted while this waits is left out.
        """
        ...
