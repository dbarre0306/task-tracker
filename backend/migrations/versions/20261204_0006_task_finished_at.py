"""task finished_at

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-04 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True))
    # The best guess for tasks already finished: when they were last changed.
    op.execute("UPDATE tasks SET finished_at = updated_at WHERE status IN ('done', 'cancelled')")


def downgrade() -> None:
    op.drop_column("tasks", "finished_at")
