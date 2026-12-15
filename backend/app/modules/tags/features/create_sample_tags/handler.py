import uuid
from dataclasses import dataclass

from app.modules.tags.domain.errors import TagLimitReached
from app.modules.tags.domain.tag import MAX_TAGS_PER_TEAM, Tag, TagColor
from app.modules.tags.features.create_sample_tags.unit_of_work import CreateSampleTagsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class SampleTag:
    name: str
    color: TagColor
    is_active: bool


@dataclass(frozen=True)
class CreateSampleTags:
    team_id: uuid.UUID
    tags: list[SampleTag]


def would_pass_tag_limit(tag_count: int, adding: int) -> bool:
    """Adding `adding` tags to a team that has `tag_count` would leave it with too many."""
    return tag_count + adding > MAX_TAGS_PER_TEAM


async def handle(cmd: CreateSampleTags, actor: Actor, uow: CreateSampleTagsUnitOfWork) -> list[Tag]:
    """Add the sample tags to a new team, in order, and return them.

    Seeds a new workspace's teams, so it skips what `tags.create` does for a person's action: no
    audit entries and no team lock (no one else can see the team yet). A tag may start inactive,
    as one whose time has passed. The actor must still be allowed to write tags in the team, and
    the team can't end up with more tags than it may.
    """
    await uow.authorize(actor, Action.TAG_WRITE, team_id=cmd.team_id)
    if would_pass_tag_limit(await uow.tags.count_in_team(cmd.team_id), len(cmd.tags)):
        raise TagLimitReached
    created: list[Tag] = []
    for sample in cmd.tags:
        tag = Tag(team_id=cmd.team_id, name=sample.name, color=sample.color)
        tag.is_active = sample.is_active
        await uow.tags.add(tag)
        created.append(tag)
    return created
