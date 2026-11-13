import uuid
from datetime import datetime

from app.shared.domain.values import Email


class User:
    def __init__(
        self,
        email: str,
        password_hash: str,
        full_name: str,
        is_active: bool = True,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.email = email
        self.password_hash = password_hash
        self.full_name = full_name
        self.is_active = is_active
        self.created_at = created_at
        self.updated_at = updated_at

    @classmethod
    def create(cls, email: Email, password_hash: str, full_name: str) -> "User":
        return cls(email=email.value, password_hash=password_hash, full_name=full_name)
