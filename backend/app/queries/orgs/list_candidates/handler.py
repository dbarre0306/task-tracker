import uuid
from dataclasses import dataclass

from app.queries.orgs.list_candidates.model import Candidate
from app.queries.orgs.list_candidates.unit_of_work import ListCandidatesUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListCandidates:
    org_id: uuid.UUID
    search: str
    limit: int


@dataclass(frozen=True)
class CandidatePage:
    candidates: list[Candidate]
    has_more: bool


async def handle(cmd: ListCandidates, actor: Actor, uow: ListCandidatesUnitOfWork) -> CandidatePage:
    """The people of the org's workspace who could be added to it, by name. Owners only, as
    adding is: the list is what `orgs.addMember` would accept."""
    await uow.authorize(actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    candidates, has_more = await uow.candidate_list.list_for_org(
        cmd.org_id, text=cmd.search, limit=cmd.limit
    )
    return CandidatePage(candidates, has_more)
