import uuid
from dataclasses import dataclass

from app.modules.tags.domain.errors import TagLimitReached
from app.modules.tags.domain.tag import Tag, TagColor, is_at_tag_limit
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
    """Create the tag in the org, audited, unless the org has all the tags it may.

    The org is locked before its tags are counted, so two creates at the last free place queue
    up and the second sees the first (`tag_limit_reached`).
    """
    await uow.authorize(actor, Action.TAG_WRITE, org_id=cmd.org_id)
    await uow.lock_org(cmd.org_id)
    if is_at_tag_limit(await uow.tags.count_in_org(cmd.org_id)):
        raise TagLimitReached
    tag = Tag(org_id=cmd.org_id, name=cmd.name, color=cmd.color)
    await uow.tags.add(tag)
    await record_tag_created(uow, actor, tag)
    return tag
