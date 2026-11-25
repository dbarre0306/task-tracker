from app.modules.users.domain.user import User
from app.modules.users.features.me.unit_of_work import MeUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import AuthError


async def handle(actor: Actor, uow: MeUnitOfWork) -> User:
    user = await uow.users.get(actor.user_id)
    if user is None or not user.is_active:
        raise AuthError("invalid_auth", "Invalid or expired session.")
    return user
