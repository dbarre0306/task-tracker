import uuid
from dataclasses import dataclass
from typing import Any

from app.modules.tags.domain.tag import Tag, TagEdits
from app.modules.tags.features.update_tag.unit_of_work import UpdateTagUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class UpdateTag:
    tag_id: uuid.UUID
    edits: TagEdits


async def record_tag_updated(
    uow: UpdateTagUnitOfWork, actor: Actor, tag: Tag, changes: dict[str, dict[str, Any]]
) -> None:
    """Audit what the actor changed on the tag, before and after."""
    await uow.record_entry(
        org_id=tag.org_id,
        actor_id=actor.user_id,
        action="tag.updated",
        entity_type="tag",
        entity_id=tag.id,
        changes=changes,
    )


def as_audit_values(changes: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The changes with colors as their stored names, so the audit entry is plain JSON."""
    return {
        side: {k: getattr(v, "value", v) for k, v in values.items()}
        for side, values in changes.items()
    }


async def handle(cmd: UpdateTag, actor: Actor, uow: UpdateTagUnitOfWork) -> Tag:
    """Change the tag's name, color or state; only owners may.

    A missing tag and one in an org the actor is not in give the same `NotFound`, so ids don't
    leak existence. A name another of the org's tags has (in any case, inactive ones included) is
    `tag_name_taken`. Only a real change is saved and audited.
    """
    tag = await uow.tags.get(cmd.tag_id)
    if tag is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.TAG_WRITE, org_id=tag.org_id)
    changes = tag.edit(cmd.edits)
    if not changes["after"]:
        return tag
    await uow.tags.save(tag)
    await record_tag_updated(uow, actor, tag, as_audit_values(changes))
    return tag
