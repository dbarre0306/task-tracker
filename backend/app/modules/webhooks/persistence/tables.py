"""Tables owned by the webhooks module."""

from sqlalchemy import (
    ARRAY,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    Uuid,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus
from app.persistence.metadata import metadata, timestamps

webhooks = Table(
    "webhooks",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("org_id", Uuid, ForeignKey("organizations.id"), nullable=False, index=True),
    Column("url", String(2048), nullable=False),
    Column("secret", String(128), nullable=False),
    Column("events", ARRAY(String(64)), nullable=False),
    Column("is_active", Boolean, nullable=False, server_default=true()),
    # Set when the worker turns the webhook off after too many failed deliveries in a row.
    Column("disabled_at", DateTime(timezone=True), nullable=True),
    Column("disabled_reason", Text, nullable=True),
    Column("consecutive_failures", Integer, nullable=False, server_default=text("0")),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    *timestamps(),
)

# The outbox: one row per (webhook, event) to deliver; the worker claims due rows.
webhook_deliveries = Table(
    "webhook_deliveries",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("webhook_id", Uuid, ForeignKey("webhooks.id"), nullable=False, index=True),
    Column("event", String(64), nullable=False),
    Column("payload", JSONB, nullable=False),
    Column(
        "status",
        Enum(
            DeliveryStatus,
            name="status",
            native_enum=False,
            length=16,
            values_callable=lambda statuses: [s.value for s in statuses],
        ),
        nullable=False,
        server_default="pending",
    ),
    Column("attempts", Integer, nullable=False, server_default=text("0")),
    Column("next_attempt_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("last_error", Text, nullable=True),
    *timestamps(),
    Index("ix_webhook_deliveries_status_next_attempt_at", "status", "next_attempt_at"),
)
