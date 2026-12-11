import uuid

from app.modules.tags.domain.tag import Tag, TagColor, TagEdits


def _tag() -> Tag:
    return Tag(uuid.uuid4(), "Bug", TagColor.RED)


def test_a_new_tag_is_active() -> None:
    assert _tag().is_active is True


def test_edit_applies_the_fields_set_and_reports_only_real_changes() -> None:
    tag = _tag()

    changes = tag.edit(TagEdits(name="Defect", color=TagColor.RED, is_active=False))

    assert (tag.name, tag.color, tag.is_active) == ("Defect", TagColor.RED, False)
    assert changes == {
        "before": {"name": "Bug", "is_active": True},
        "after": {"name": "Defect", "is_active": False},
    }


def test_edit_with_nothing_new_changes_nothing() -> None:
    tag = _tag()

    changes = tag.edit(TagEdits(name="Bug", color=TagColor.RED))

    assert changes == {"before": {}, "after": {}}
    assert (tag.name, tag.color, tag.is_active) == ("Bug", TagColor.RED, True)
