import uuid
from dataclasses import dataclass

from app.queries.tags.list_tags.model import ActiveFilter, SortDirection, TagListItem, TagSort
from app.queries.tags.list_tags.unit_of_work import ListTagsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListTags:
    team_id: uuid.UUID
    search: str
    active: ActiveFilter
    sort: TagSort
    direction: SortDirection
    limit: int


@dataclass(frozen=True)
class TagPage:
    tags: list[TagListItem]
    has_more: bool


async def handle(cmd: ListTags, actor: Actor, uow: ListTagsUnitOfWork) -> TagPage:
    """The team's first `limit` tags that match the search and state, in order.

    Anyone in the team may list. `has_more` says whether more tags follow.
    """
    await uow.authorize(actor, Action.TEAM_READ, team_id=cmd.team_id)
    tags, has_more = await uow.tag_list.list_for_team(
        cmd.team_id,
        text=cmd.search,
        active=cmd.active,
        sort=cmd.sort,
        direction=cmd.direction,
        limit=cmd.limit,
    )
    return TagPage(tags, has_more)
