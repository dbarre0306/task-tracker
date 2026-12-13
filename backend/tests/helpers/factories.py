"""Test data factories. Entities and their factories are added story by story."""

import uuid
from datetime import UTC, datetime, timedelta

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.users.domain.user import User
from app.shared.domain.permissions import Role

# The "Test" workspace the 0010 migration creates, so DB tests can insert users and orgs.
TEST_WORKSPACE_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")


def make_user(email: str | None = None, **overrides: object) -> User:
    fields: dict[str, object] = {
        "email": email or f"{uuid.uuid4().hex}@example.test",
        "full_name": "Test User",
        "workspace_id": TEST_WORKSPACE_ID,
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


def make_organization(**overrides: object) -> Organization:
    fields: dict[str, object] = {
        "name": "Test Org",
        "slug": uuid.uuid4().hex[:12],
        "workspace_id": TEST_WORKSPACE_ID,
    }
    fields.update(overrides)
    return Organization(**fields)  # type: ignore[arg-type]


def make_membership(
    user_id: uuid.UUID, org_id: uuid.UUID, role: Role = Role.OWNER, **overrides: object
) -> Membership:
    return Membership(user_id=user_id, org_id=org_id, role=role, **overrides)  # type: ignore[arg-type]
