import uuid
from datetime import datetime
from enum import StrEnum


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


class Tag:
    """A named, colored label shared by every project in an org. Names are unique per org,
    ignoring case, inactive tags included. A tag starts active."""

    def __init__(
        self,
        org_id: uuid.UUID,
        name: str,
        color: TagColor,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.org_id = org_id
        self.name = name
        self.color = color
        self.created_at = created_at
        self.updated_at = updated_at
        self.is_active = True
