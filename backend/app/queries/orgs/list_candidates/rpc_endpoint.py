from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.orgs.list_candidates import handler
from app.queries.orgs.list_candidates.schemas import (
    CandidateOut,
    OrgsListCandidatesRequest,
    OrgsListCandidatesResponse,
)
from app.queries.orgs.list_candidates.unit_of_work import ListCandidatesUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "orgs.listCandidates", response_model=OrgsListCandidatesResponse)
async def orgs_list_candidates(
    params: Annotated[OrgsListCandidatesRequest, Query()],
    uow: ListCandidatesUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsListCandidatesResponse:
    cmd = handler.ListCandidates(params.org_id, params.search, params.limit)
    page = await handler.handle(cmd, actor, uow)
    return OrgsListCandidatesResponse(
        candidates=[CandidateOut.model_validate(c, from_attributes=True) for c in page.candidates],
        has_more=page.has_more,
    )
