"""Tables owned by the tags module."""

from sqlalchemy import Boolean, Column, Enum, ForeignKey, Index, String, Table, Uuid, func, true

from app.modules.tags.domain.tag import TagColor
from app.persistence.metadata import metadata, timestamps

tags = Table(
    "tags",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("org_id", Uuid, ForeignKey("organizations.id"), nullable=False),
    Column("name", String(30), nullable=False),
    # Stored as the lowercase value ('blue'), guarded by ck_tags_tag_color.
    Column(
        "color",
        Enum(
            TagColor,
            name="tag_color",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=lambda colors: [c.value for c in colors],
        ),
        nullable=False,
    ),
    *timestamps(),
    # An inactive tag stays on the tasks that have it but is no longer offered for new ones; it
    # keeps its name, so it can be turned back on.
    Column("is_active", Boolean, nullable=False, server_default=true()),
)

# Names are unique per org ignoring case, so "Bug" and "bug" can't both exist.
Index("uq_tags_org_id_lower_name", tags.c.org_id, func.lower(tags.c.name), unique=True)
