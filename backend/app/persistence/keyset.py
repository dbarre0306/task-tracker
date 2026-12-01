"""Opaque cursors and keyset (seek) pagination helpers. Never OFFSET."""

import base64
import json
from collections.abc import Sequence
from typing import Any

from sqlalchemy import ColumnElement, and_, or_

from app.shared.domain.errors import DomainValidationError


def encode_cursor(values: Sequence[Any]) -> str:
    raw = json.dumps(list(values), default=str).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> list[Any]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        value = json.loads(base64.urlsafe_b64decode(padded))
    except ValueError as exc:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.") from exc
    if not isinstance(value, list):
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.")
    return value


def parse_cursor(cursor: str, *types: type) -> tuple[Any, ...]:
    """Decode `cursor` into exactly one value per type in `types`, or raise `invalid_cursor`.

    `str` values must be strings; any other type (e.g. `uuid.UUID`) is built from its string form,
    which is how `encode_cursor` stores it.
    """
    values = decode_cursor(cursor)
    if len(values) != len(types) or not all(isinstance(v, str) for v in values):
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.")
    try:
        return tuple(t(v) for t, v in zip(types, values, strict=True))
    except ValueError as exc:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.") from exc


def after(
    columns: Sequence[ColumnElement[Any]], values: Sequence[Any], descending: Sequence[bool]
) -> ColumnElement[bool]:
    """WHERE clause selecting rows strictly after `values` in the given sort order.

    Expands (a, b) > (x, y) into `a > x OR (a = x AND b > y)` so mixed directions work.
    """
    clauses: list[ColumnElement[bool]] = []
    for i, (col, val, desc) in enumerate(zip(columns, values, descending, strict=True)):
        eq = [c == v for c, v in zip(columns[:i], values[:i], strict=True)]
        cmp = col < val if desc else col > val
        clauses.append(and_(*eq, cmp))
    return or_(*clauses)
