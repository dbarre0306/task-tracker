from enum import StrEnum


class WebhookEvent(StrEnum):
    """The events a webhook may subscribe to: every one a writing slice emits.

    `tests/architecture/test_webhook_events.py` keeps this list equal to the slices' own.
    """

    TASK_CREATED = "task.created"
    TASK_UPDATED = "task.updated"
    TASK_DELETED = "task.deleted"
    TAG_DELETED = "tag.deleted"
    COMMENT_CREATED = "comment.created"
