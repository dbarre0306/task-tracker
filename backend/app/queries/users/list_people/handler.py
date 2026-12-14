from dataclasses import dataclass

from app.queries.users.list_people.model import Person
from app.queries.users.list_people.unit_of_work import ListPeopleUnitOfWork
from app.shared.actor import Actor


@dataclass(frozen=True)
class ListPeople:
    search: str
    limit: int


@dataclass(frozen=True)
class PeoplePage:
    people: list[Person]
    has_more: bool
    people_count: int
    """Everyone in the workspace, whatever the search: what its cap is measured against."""


async def handle(cmd: ListPeople, actor: Actor, uow: ListPeopleUnitOfWork) -> PeoplePage:
    """The people of the actor's own workspace, by name. Anyone signed in may look: it is who
    they work with. No other workspace is ever reachable, as the actor picks the workspace."""
    people, has_more = await uow.people.list_for_workspace_of(
        actor.user_id, text=cmd.search, limit=cmd.limit
    )
    people_count = await uow.people.count_workspace_of(actor.user_id)
    return PeoplePage(people, has_more, people_count)
