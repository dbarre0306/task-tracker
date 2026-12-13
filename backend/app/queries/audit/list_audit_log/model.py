"""What the audit log returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol


class EntityType(StrEnum):
    """The kinds of things the writing slices audit: what `audit.list` can filter on."""

    ORGANIZATION = "organization"
    MEMBERSHIP = "membership"
    PROJECT = "project"
    TASK = "task"
    TAG = "tag"
    COMMENT = "comment"
    WEBHOOK = "webhook"


@dataclass(frozen=True)
class AuditActor:
    id: uuid.UUID
    full_name: str


@dataclass(frozen=True)
class AuditItem:
    """One entry: who did what to which thing, when, and its before/after `changes`."""

    id: uuid.UUID
    action: str
    entity_type: str
    entity_id: uuid.UUID
    actor: AuditActor
    changes: dict[str, Any]
    created_at: datetime


@dataclass(frozen=True)
class AuditFilter:
    org_id: uuid.UUID
    entity_type: EntityType | None = None
    actor_id: uuid.UUID | None = None


class AuditLogQuery(Protocol):
    async def page(
        self, where: AuditFilter, *, limit: int, cursor: str | None
    ) -> tuple[list[AuditItem], str]:
        """One page of the org's entries matching `where`, newest first (the id breaks ties),
        and an opaque cursor for the next page, `""` on the last."""
        ...
