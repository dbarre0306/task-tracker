import uuid
from dataclasses import dataclass

from app.modules.tags.domain.tag import Tag, TagColor
from app.modules.tags.features.create_tag.unit_of_work import CreateTagUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class CreateTag:
    org_id: uuid.UUID
    name: str
    color: TagColor


async def record_tag_created(uow: CreateTagUnitOfWork, actor: Actor, tag: Tag) -> None:
    """Audit that the actor created the tag."""
    await uow.record_entry(
        org_id=tag.org_id,
        actor_id=actor.user_id,
        action="tag.created",
        entity_type="tag",
        entity_id=tag.id,
        changes={"after": {"name": tag.name, "color": tag.color.value, "is_active": tag.is_active}},
    )


async def handle(cmd: CreateTag, actor: Actor, uow: CreateTagUnitOfWork) -> Tag:
    """Create the tag in the org, audited."""
    await uow.authorize(actor, Action.TAG_WRITE, org_id=cmd.org_id)
    tag = Tag(org_id=cmd.org_id, name=cmd.name, color=cmd.color)
    await uow.tags.add(tag)
    await record_tag_created(uow, actor, tag)
    return tag
