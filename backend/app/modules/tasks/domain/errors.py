from app.shared.domain.errors import DomainValidationError, VersionConflict


class TaskVersionConflict(VersionConflict):
    """The task was changed by someone else after the caller read it."""

    code = "task_version_conflict"
    default_message = "This task was changed by someone else since you opened it."


class WipLimitExceeded(DomainValidationError):
    """Putting the task in progress would give its assignee more work in progress than their
    limit in the org allows."""

    def __init__(self, wip_limit: int, in_progress: int) -> None:
        tasks = "task" if in_progress == 1 else "tasks"
        super().__init__(
            "wip_limit_exceeded",
            f"The assignee already has {in_progress} {tasks} in progress, "
            f"and their limit is {wip_limit}.",
            details={"wip_limit": wip_limit, "in_progress": in_progress},
        )


class UnknownTags(DomainValidationError):
    """Some of the tags are not tags of the task's org (or don't exist at all)."""

    def __init__(self, tag_ids: list[str]) -> None:
        super().__init__(
            "unknown_tag",
            "Some of these tags are not in this organization.",
            details={"tag_ids": tag_ids},
        )


class InactiveTagsAdded(DomainValidationError):
    """Inactive tags stay on the tasks that have them but can't be put on others."""

    def __init__(self, tag_ids: list[str]) -> None:
        super().__init__(
            "tag_inactive",
            "Inactive tags can't be added to a task.",
            details={"tag_ids": tag_ids},
        )
