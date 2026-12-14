from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.teams.list_candidates import handler
from app.queries.teams.list_candidates.schemas import (
    CandidateOut,
    TeamsListCandidatesRequest,
    TeamsListCandidatesResponse,
)
from app.queries.teams.list_candidates.unit_of_work import ListCandidatesUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "teams.listCandidates", response_model=TeamsListCandidatesResponse)
async def teams_list_candidates(
    params: Annotated[TeamsListCandidatesRequest, Query()],
    uow: ListCandidatesUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsListCandidatesResponse:
    cmd = handler.ListCandidates(params.team_id, params.search, params.limit)
    page = await handler.handle(cmd, actor, uow)
    return TeamsListCandidatesResponse(
        candidates=[CandidateOut.model_validate(c, from_attributes=True) for c in page.candidates],
        has_more=page.has_more,
    )
