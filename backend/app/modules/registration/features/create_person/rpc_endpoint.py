from fastapi import APIRouter, Depends

from app.modules.registration.features.create_person import handler
from app.modules.registration.features.create_person.schemas import (
    UsersCreateRequest,
    UsersCreateResponse,
)
from app.modules.registration.features.create_person.unit_of_work import (
    CreatePersonUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_post(router, "users.create", response_model=UsersCreateResponse)
async def users_create(
    body: UsersCreateRequest,
    uow: CreatePersonUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> UsersCreateResponse:
    person = await handler.handle(handler.CreatePerson(body.full_name), actor, uow)
    return UsersCreateResponse(
        user=UserOut(id=person.id, email=person.email, full_name=person.full_name)
    )
