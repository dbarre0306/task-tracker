"""Test data factories. Entities and their factories are added story by story."""

import uuid
from datetime import UTC, datetime, timedelta

from app.shared.domain.entities.password_credential import PasswordCredential
from app.shared.domain.entities.refresh_token import RefreshToken
from app.shared.domain.entities.user import User


def make_user(email: str | None = None, **overrides: object) -> User:
    fields: dict[str, object] = {
        "email": email or f"{uuid.uuid4().hex}@example.test",
        "full_name": "Test User",
    }
    fields.update(overrides)
    return User(**fields)  # type: ignore[arg-type]


def make_password_credential(user: User, **overrides: object) -> PasswordCredential:
    fields: dict[str, object] = {
        "user_id": user.id,
        "email": user.email,
        "password_hash": "hash",
    }
    fields.update(overrides)
    return PasswordCredential(**fields)  # type: ignore[arg-type]


def make_refresh_token(user_id: uuid.UUID, **overrides: object) -> RefreshToken:
    fields: dict[str, object] = {
        "user_id": user_id,
        "family_id": uuid.uuid4().hex,
        "token_hash": uuid.uuid4().hex,
        "expires_at": datetime.now(UTC) + timedelta(days=7),
    }
    fields.update(overrides)
    return RefreshToken(**fields)  # type: ignore[arg-type]
