import uuid

from app.modules.comments.domain.comment import Comment, action_to_delete
from app.shared.domain.permissions import Action

AUTHOR, SOMEONE_ELSE = uuid.uuid4(), uuid.uuid4()


def test_deleting_your_own_comment_needs_only_the_right_to_comment() -> None:
    comment = Comment(uuid.uuid4(), AUTHOR, "Hi")
    assert action_to_delete(comment, AUTHOR) is Action.COMMENT_WRITE


def test_deleting_someone_elses_needs_the_right_to_delete_any() -> None:
    comment = Comment(uuid.uuid4(), AUTHOR, "Hi")
    assert action_to_delete(comment, SOMEONE_ELSE) is Action.COMMENT_DELETE_ANY
