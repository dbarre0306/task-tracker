import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any


class TagColor(StrEnum):
    """The fixed palette a tag's color comes from; the frontend maps each to theme tokens, so a
    chip stays readable in light and dark mode."""

    GRAY = "gray"
    RED = "red"
    ORANGE = "orange"
    AMBER = "amber"
    GREEN = "green"
    TEAL = "teal"
    BLUE = "blue"
    INDIGO = "indigo"
    PURPLE = "purple"
    PINK = "pink"


MAX_TAGS_PER_TEAM = 10
"""One tag per palette color, on average. Inactive tags count too: deleting one frees its place."""


def is_at_tag_limit(tag_count: int) -> bool:
    """The team has as many tags as it may, so it can't create another."""
    return tag_count >= MAX_TAGS_PER_TEAM


@dataclass(frozen=True)
class TagEdits:
    """The fields an edit sets; None means "leave as it is" (none of them can be cleared)."""

    name: str | None = None
    color: TagColor | None = None
    is_active: bool | None = None


class Tag:
    """A named, colored label shared by every project in a team. Names are unique per team,
    ignoring case, inactive tags included. A tag starts active."""

    def __init__(
        self,
        team_id: uuid.UUID,
        name: str,
        color: TagColor,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.team_id = team_id
        self.name = name
        self.color = color
        self.created_at = created_at
        self.updated_at = updated_at
        self.is_active = True

    def edit(self, edits: TagEdits) -> dict[str, dict[str, Any]]:
        """Apply the edits and return what really changed as `{"before": ..., "after": ...}`
        holding only those fields (both empty when nothing did)."""
        before: dict[str, Any] = {}
        after: dict[str, Any] = {}
        for field in ("name", "color", "is_active"):
            value = getattr(edits, field)
            if value is None or value == getattr(self, field):
                continue
            before[field] = getattr(self, field)
            after[field] = value
            setattr(self, field, value)
        return {"before": before, "after": after}
