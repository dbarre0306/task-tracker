from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.registration.domain.people import MAX_PEOPLE_PER_WORKSPACE
from app.queries.users.list_people import handler
from app.queries.users.list_people.schemas import PersonOut, UsersListRequest, UsersListResponse
from app.queries.users.list_people.unit_of_work import ListPeopleUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "users.list", response_model=UsersListResponse)
async def users_list(
    params: Annotated[UsersListRequest, Query()],
    uow: ListPeopleUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> UsersListResponse:
    page = await handler.handle(handler.ListPeople(params.search, params.limit), actor, uow)
    return UsersListResponse(
        people=[PersonOut.model_validate(p, from_attributes=True) for p in page.people],
        has_more=page.has_more,
        people_count=page.people_count,
        people_limit=MAX_PEOPLE_PER_WORKSPACE,
    )
