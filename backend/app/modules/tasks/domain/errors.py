from app.shared.domain.errors import VersionConflict


class TaskVersionConflict(VersionConflict):
    """The task was changed by someone else after the caller read it."""

    code = "task_version_conflict"
    default_message = "This task was changed by someone else since you opened it."
