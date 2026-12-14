import re
import unicodedata
import uuid
from datetime import datetime

MIN_SLUG_LENGTH = 3
MAX_SLUG_LENGTH = 40


class Workspace:
    """A visitor's own corner of the app: its users and teams never see another workspace's."""

    def __init__(
        self,
        name: str,
        slug: str,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.name = name
        self.slug = slug
        self.created_at = created_at
        self.updated_at = updated_at


def plain_letters(text: str) -> str:
    """`text` lowercased with accents dropped and anything but a-z and 0-9 removed."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_text.lower())


def workspace_slug(name: str) -> str:
    """The name as it is compared for uniqueness and used in email domains: "Blue Harbor",
    "blue harbor" and "BlueHarbor" are all `blueharbor`."""
    return plain_letters(name)[:MAX_SLUG_LENGTH]


def is_usable_slug(slug: str) -> bool:
    """Long enough to be a recognisable email domain."""
    return len(slug) >= MIN_SLUG_LENGTH
