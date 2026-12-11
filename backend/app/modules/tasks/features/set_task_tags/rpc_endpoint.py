from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.tasks.features.set_task_tags import handler
from app.modules.tasks.features.set_task_tags.schemas import (
    TaskOut,
    TasksSetTagsRequest,
    TasksSetTagsResponse,
)
from app.modules.tasks.features.set_task_tags.unit_of_work import SetTaskTagsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "tasks.setTags", response_model=TasksSetTagsResponse)
async def tasks_set_tags(
    body: TasksSetTagsRequest,
    uow: SetTaskTagsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    edited_at: datetime = Depends(now),
) -> TasksSetTagsResponse:
    cmd = handler.SetTaskTags(body.task_id, frozenset(body.tag_ids), edited_at)
    tagged = await handler.handle(cmd, actor, uow)
    return TasksSetTagsResponse(task=task_out(tagged))


def task_out(tagged: handler.TaggedTask) -> TaskOut:
    """The task's own fields, read off the entity, plus its tags in a fixed order."""
    fields = {
        name: getattr(tagged.task, name) for name in TaskOut.model_fields if name != "tag_ids"
    }
    return TaskOut(**fields, tag_ids=sorted(tagged.tag_ids, key=str))
