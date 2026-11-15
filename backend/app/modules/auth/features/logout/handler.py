from dataclasses import dataclass
from datetime import datetime

from app.modules.auth.features.logout.ports import LogoutUoW
from app.shared.security import hash_refresh_token


@dataclass(frozen=True)
class Logout:
    raw_token: str | None


async def handle(cmd: Logout, uow: LogoutUoW, now: datetime) -> None:
    """Revoke the whole family of the presented token; silently no-op if missing/unknown."""
    if not cmd.raw_token:
        return
    token = await uow.refresh_tokens.get_by_hash_for_update(hash_refresh_token(cmd.raw_token))
    if token is None:
        return
    await uow.refresh_tokens.revoke_family(token.family_id, now)
    await uow.commit()
