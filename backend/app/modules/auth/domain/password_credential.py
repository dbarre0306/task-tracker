import uuid
from datetime import datetime


class PasswordCredential:
    def __init__(
        self,
        user_id: uuid.UUID,
        email: str,
        password_hash: str,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.user_id = user_id
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at
        self.updated_at = updated_at
