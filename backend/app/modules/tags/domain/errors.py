from app.modules.tags.domain.tag import MAX_TAGS_PER_ORG
from app.shared.domain.errors import DomainValidationError


class TagLimitReached(DomainValidationError):
    """The org already has as many tags as it may, inactive ones included."""

    def __init__(self) -> None:
        super().__init__(
            "tag_limit_reached",
            f"An organization can have at most {MAX_TAGS_PER_ORG} tags, inactive ones included.",
            details={"limit": MAX_TAGS_PER_ORG},
        )
