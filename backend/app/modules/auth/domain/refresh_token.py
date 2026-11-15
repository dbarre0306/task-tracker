import uuid
from datetime import datetime


class RefreshToken:
    def __init__(
        self,
        user_id: uuid.UUID,
        family_id: str,
        token_hash: str,
        expires_at: datetime,
        used_at: datetime | None = None,
        revoked_at: datetime | None = None,
        id: uuid.UUID | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.user_id = user_id
        self.family_id = family_id
        self.token_hash = token_hash
        self.expires_at = expires_at
        self.used_at = used_at
        self.revoked_at = revoked_at

    def is_usable(self, now: datetime) -> bool:
        return self.used_at is None and self.revoked_at is None and self.expires_at > now
