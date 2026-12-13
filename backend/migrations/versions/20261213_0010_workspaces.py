"""workspaces: every user and org belongs to one; org slugs are unique per workspace

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-13 10:00:00.000000

Users and orgs that exist before workspaces (the seeded test accounts and demo data) all go into
one "Test" workspace with a fixed id, which the test helpers and seed scripts rely on.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TEST_WORKSPACE_ID = "00000000-0000-4000-8000-000000000001"


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("slug", sa.String(length=40), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspaces")),
        sa.UniqueConstraint("slug", name=op.f("uq_workspaces_slug")),
    )
    op.execute(
        f"INSERT INTO workspaces (id, name, slug) VALUES ('{TEST_WORKSPACE_ID}', 'Test', 'test')"
    )

    for table in ("users", "organizations"):
        op.add_column(table, sa.Column("workspace_id", sa.Uuid(), nullable=True))
        op.execute(f"UPDATE {table} SET workspace_id = '{TEST_WORKSPACE_ID}'")
        op.alter_column(table, "workspace_id", nullable=False)
        op.create_index(op.f(f"ix_{table}_workspace_id"), table, ["workspace_id"])
        op.create_foreign_key(
            op.f(f"fk_{table}_workspace_id_workspaces"),
            table,
            "workspaces",
            ["workspace_id"],
            ["id"],
        )

    op.drop_constraint(op.f("uq_organizations_slug"), "organizations", type_="unique")
    op.create_unique_constraint(
        op.f("uq_organizations_workspace_id_slug"), "organizations", ["workspace_id", "slug"]
    )


def downgrade() -> None:
    # Fails if two workspaces have an org with the same slug, as it should.
    op.drop_constraint(op.f("uq_organizations_workspace_id_slug"), "organizations", type_="unique")
    op.create_unique_constraint(op.f("uq_organizations_slug"), "organizations", ["slug"])
    for table in ("organizations", "users"):
        op.drop_constraint(op.f(f"fk_{table}_workspace_id_workspaces"), table, type_="foreignkey")
        op.drop_index(op.f(f"ix_{table}_workspace_id"), table_name=table)
        op.drop_column(table, "workspace_id")
    op.drop_table("workspaces")
