"""The webhooks module's list of events can't drift from what the writing slices emit."""

from app.modules.comments.features.add_comment import events as add_comment
from app.modules.tags.features.delete_tag import events as delete_tag
from app.modules.tasks.features.create_task import events as create_task
from app.modules.tasks.features.delete_task import events as delete_task
from app.modules.tasks.features.move_task import events as move_task
from app.modules.tasks.features.set_task_tags import events as set_task_tags
from app.modules.tasks.features.update_task import events as update_task
from app.modules.webhooks.domain.events import WebhookEvent

EMITTED = {
    create_task.TASK_CREATED,
    update_task.TASK_UPDATED,
    move_task.TASK_UPDATED,
    set_task_tags.TASK_UPDATED,
    delete_task.TASK_DELETED,
    delete_tag.TAG_DELETED,
    add_comment.COMMENT_CREATED,
}


def test_every_emitted_event_is_a_webhook_event() -> None:
    assert EMITTED == {e.value for e in WebhookEvent}
