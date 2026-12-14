import uuid

import pytest

from app.persistence.keyset import encode_cursor, parse_cursor
from app.shared.domain.errors import DomainValidationError


def test_parses_one_string() -> None:
    assert parse_cursor(encode_cursor(["API"]), str) == ("API",)


def test_builds_non_string_parts_from_their_string_form() -> None:
    team_id = uuid.uuid4()

    assert parse_cursor(encode_cursor(["Acme", team_id]), str, uuid.UUID) == ("Acme", team_id)


@pytest.mark.parametrize(
    "cursor",
    [
        "%%%garbage",
        encode_cursor([]),
        encode_cursor(["API", "extra"]),
        encode_cursor([1]),
        encode_cursor([None]),
    ],
)
def test_wrong_shape_is_invalid_cursor(cursor: str) -> None:
    with pytest.raises(DomainValidationError) as exc:
        parse_cursor(cursor, str)

    assert exc.value.code == "invalid_cursor"


def test_unparseable_uuid_is_invalid_cursor() -> None:
    with pytest.raises(DomainValidationError) as exc:
        parse_cursor(encode_cursor(["Acme", "not-a-uuid"]), str, uuid.UUID)

    assert exc.value.code == "invalid_cursor"
