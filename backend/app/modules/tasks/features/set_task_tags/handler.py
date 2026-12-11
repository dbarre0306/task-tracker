import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.tasks.domain.errors import InactiveTagsAdded, UnknownTags
from app.modules.tasks.domain.tagging import TagInfo, inactive_tags_added, unknown_tag_ids
from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.set_task_tags.events import (
    TASK_UPDATED,
    sorted_ids,
    tag_changes,
    task_updated_payload,
)
from app.modules.tasks.features.set_task_tags.unit_of_work import SetTaskTagsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class SetTaskTags:
    task_id: uuid.UUID
    tag_ids: frozenset[uuid.UUID]
    now: datetime


@dataclass(frozen=True)
class TaggedTask:
    task: Task
    tag_ids: frozenset[uuid.UUID]


async def handle(cmd: SetTaskTags, actor: Actor, uow: SetTaskTagsUnitOfWork) -> TaggedTask:
    """Make `tag_ids` the task's whole set of tags.

    The actor must be allowed to write tasks in the task's org. A missing or deleted task, one in
    a deleted project and one in an org the actor is not in all give the same `NotFound`, so ids
    don't leak existence. Every tag must be one of the org's (`UnknownTags` otherwise), and an
    inactive tag may stay on a task that has it but not be added (`InactiveTagsAdded`). The task
    is locked while its tags are replaced, so two calls at once apply one after the other. A real
    change bumps the task's version, is audited and queues a "task updated" event for the org's
    webhooks; a call that changes nothing does none of that.
    """
    task = await uow.tasks.get(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.TASK_WRITE, org_id=project.org_id)
    task = await uow.tasks.lock(cmd.task_id)
    if task is None:  # deleted between the read and the lock
        raise NotFound("organization")
    current = await uow.tasks.tag_ids(task.id)
    found = [TagInfo(t.id, t.is_active) for t in await uow.find_tags(project.org_id, cmd.tag_ids)]
    if unknown := unknown_tag_ids(cmd.tag_ids, found):
        raise UnknownTags(sorted_ids(unknown))
    if inactive := inactive_tags_added(current, found):
        raise InactiveTagsAdded(sorted_ids(inactive))
    if cmd.tag_ids == current:
        return TaggedTask(task, current)
    await uow.tasks.replace_tags(task.id, cmd.tag_ids)
    task.touch(cmd.now)
    await uow.tasks.save(task)
    await record_task_tags_changed(uow, actor, project.org_id, task, current, cmd.tag_ids)
    payload = task_updated_payload(task, current, cmd.tag_ids)
    await uow.enqueue_event(project.org_id, TASK_UPDATED, payload)
    return TaggedTask(task, cmd.tag_ids)


async def record_task_tags_changed(
    uow: SetTaskTagsUnitOfWork,
    actor: Actor,
    org_id: uuid.UUID,
    task: Task,
    before: frozenset[uuid.UUID],
    after: frozenset[uuid.UUID],
) -> None:
    """Audit the actor's change of the task's tags, before and after."""
    await uow.record_entry(
        org_id=org_id,
        actor_id=actor.user_id,
        action="task.updated",
        entity_type="task",
        entity_id=task.id,
        changes={"key": task.key, **tag_changes(before, after)},
    )
