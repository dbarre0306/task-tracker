"""workspaces: every user and team belongs to one; team slugs are unique per workspace

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-13 10:00:00.000000

The databases were reset when workspaces arrived, so no user or team exists yet to be given one.
The test suite's "Test" workspace is inserted by the `migrated_db` fixture, not here.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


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

    for table in ("users", "teams"):
        op.add_column(table, sa.Column("workspace_id", sa.Uuid(), nullable=False))
        op.create_index(op.f(f"ix_{table}_workspace_id"), table, ["workspace_id"])
        op.create_foreign_key(
            op.f(f"fk_{table}_workspace_id_workspaces"),
            table,
            "workspaces",
            ["workspace_id"],
            ["id"],
        )

    op.drop_constraint(op.f("uq_teams_slug"), "teams", type_="unique")
    op.create_unique_constraint(
        op.f("uq_teams_workspace_id_slug"), "teams", ["workspace_id", "slug"]
    )


def downgrade() -> None:
    # Fails if two workspaces have a team with the same slug, as it should.
    op.drop_constraint(op.f("uq_teams_workspace_id_slug"), "teams", type_="unique")
    op.create_unique_constraint(op.f("uq_teams_slug"), "teams", ["slug"])
    for table in ("teams", "users"):
        op.drop_constraint(op.f(f"fk_{table}_workspace_id_workspaces"), table, type_="foreignkey")
        op.drop_index(op.f(f"ix_{table}_workspace_id"), table_name=table)
        op.drop_column(table, "workspace_id")
    op.drop_table("workspaces")
