from datetime import datetime
from typing import Any

from app.modules.tags.domain.tag import Tag

TAG_DELETED = "tag.deleted"


def tag_deleted_payload(tag: Tag, deleted_at: datetime) -> dict[str, Any]:
    """The JSON body of a "tag deleted" webhook: which tag went, and when. It is off every task
    that had it, and no `task.updated` is sent for those."""
    return {"id": str(tag.id), "name": tag.name, "deleted_at": deleted_at.isoformat()}
