"""Type-level check (run by mypy): SqlUnitOfWork must satisfy every slice's port.

Add one line per slice as slices are created.
"""

from typing import cast

from app.features.auth.login.ports import LoginUoW
from app.features.auth.logout.ports import LogoutUoW
from app.features.auth.me.ports import MeUoW
from app.features.auth.refresh.ports import RefreshUoW
from app.features.auth.register.ports import RegisterUoW
from app.features.health.readiness.ports import ReadinessUoW
from app.persistence.unit_of_work import SqlUnitOfWork


def test_ports_are_satisfied() -> None:
    uow = cast(SqlUnitOfWork, None)
    _readiness: ReadinessUoW = uow  # noqa: F841
    _register: RegisterUoW = uow  # noqa: F841
    _login: LoginUoW = uow  # noqa: F841
    _refresh: RefreshUoW = uow  # noqa: F841
    _logout: LogoutUoW = uow  # noqa: F841
    _me: MeUoW = uow  # noqa: F841
