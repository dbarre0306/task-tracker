import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.tags.domain.tag import Tag
from app.modules.tags.features.delete_tag.events import TAG_DELETED, tag_deleted_payload
from app.modules.tags.features.delete_tag.unit_of_work import DeleteTagUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class DeleteTag:
    tag_id: uuid.UUID
    deleted_at: datetime


async def record_tag_deleted(uow: DeleteTagUnitOfWork, actor: Actor, tag: Tag) -> None:
    """Audit that the actor deleted the tag, and what it was."""
    await uow.record_entry(
        org_id=tag.org_id,
        actor_id=actor.user_id,
        action="tag.deleted",
        entity_type="tag",
        entity_id=tag.id,
        changes={
            "before": {"name": tag.name, "color": tag.color.value, "is_active": tag.is_active}
        },
    )


async def handle(cmd: DeleteTag, actor: Actor, uow: DeleteTagUnitOfWork) -> None:
    """Delete the tag for good, audited, with a `tag.deleted` webhook; only owners may.

    The database takes it off every task that has it. Those tasks keep their version and get
    no audit entry or `task.updated` of their own: tags aren't in the edit form, so no edit can
    conflict, and one delete stays one write however many tasks had it. Its name and its place
    under the cap are free again. A missing tag and one in an org the actor is not in give the
    same `NotFound`, so ids don't leak existence.
    """
    tag = await uow.tags.get(cmd.tag_id)
    if tag is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.TAG_WRITE, org_id=tag.org_id)
    await uow.tags.remove(tag)
    await record_tag_deleted(uow, actor, tag)
    await uow.enqueue_event(tag.org_id, TAG_DELETED, tag_deleted_payload(tag, cmd.deleted_at))
