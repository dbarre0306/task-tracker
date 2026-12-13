"""Tables owned by the orgs module."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Enum,
    ForeignKey,
    Integer,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    text,
)

from app.modules.orgs.domain.membership import MAX_WIP_LIMIT, MIN_WIP_LIMIT
from app.persistence.metadata import metadata, timestamps
from app.shared.domain.permissions import Role

organizations = Table(
    "organizations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String(80), nullable=False),
    Column("slug", String(40), nullable=False),
    Column("workspace_id", Uuid, ForeignKey("workspaces.id"), nullable=False, index=True),
    *timestamps(),
    # Slugs only need to be unique within a workspace: each has its own "Aurora Orbital".
    UniqueConstraint("workspace_id", "slug"),
)

memberships = Table(
    "memberships",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id"), nullable=False, index=True),
    Column("org_id", Uuid, ForeignKey("organizations.id"), nullable=False, index=True),
    # Stored as the lowercase value ('owner'), guarded by ck_memberships_role.
    Column(
        "role",
        Enum(
            Role,
            name="role",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=lambda roles: [r.value for r in roles],
        ),
        nullable=False,
    ),
    # How many tasks the member may have in progress in the org at once; null means no limit.
    Column("wip_limit", Integer, nullable=True, server_default=text("3")),
    *timestamps(),
    UniqueConstraint("user_id", "org_id"),
    CheckConstraint(
        f"wip_limit BETWEEN {MIN_WIP_LIMIT} AND {MAX_WIP_LIMIT}", name="wip_limit_range"
    ),
)
