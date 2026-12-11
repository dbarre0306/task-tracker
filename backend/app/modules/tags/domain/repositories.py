from typing import Protocol

from app.modules.tags.domain.tag import Tag


class TagRepository(Protocol):
    async def add(self, tag: Tag) -> None:
        """Persist the tag; a name the org already uses (in any case) is `tag_name_taken`."""
        ...
