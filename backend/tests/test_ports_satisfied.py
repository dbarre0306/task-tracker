"""Type-level check (run by mypy): SqlUnitOfWork must satisfy every slice's port.

Add one line per slice as slices are created.
"""

from typing import cast

from app.features.health.readiness.ports import ReadinessUoW
from app.persistence.unit_of_work import SqlUnitOfWork


def test_ports_are_satisfied() -> None:
    uow = cast(SqlUnitOfWork, None)
    _readiness: ReadinessUoW = uow  # noqa: F841
