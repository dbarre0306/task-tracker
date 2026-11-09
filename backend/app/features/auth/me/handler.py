from app.features.auth.me.ports import MeUoW
from app.shared.actor import Actor
from app.shared.domain.entities.user import User
from app.shared.domain.errors import AuthError


async def handle(actor: Actor, uow: MeUoW) -> User:
    user = await uow.users.get(actor.user_id)
    if user is None or not user.is_active:
        raise AuthError("invalid_auth", "Invalid or expired session.")
    return user
